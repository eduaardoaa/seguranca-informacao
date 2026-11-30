#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Laboratório de homologação (estado INICIAL, propositalmente inseguro)
#
# Execute SOMENTE na VM do laboratório (Ubuntu Server 24.04, rede host-only
# 192.168.56.0/24). Este script abre serviços vulneráveis de propósito para que
# a varredura tenha o que encontrar. Não rode em máquina pessoal ou servidor real.
#
# Uso:  sudo bash 01_setup_homologacao.sh
# =============================================================================
set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Rode como root (sudo)."; exit 1; }

DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR=/opt/app-homolog
COMPART=/srv/compartilhado

# systemd disponível? (VM: sim; container de teste: não)
tem_systemd() { [[ -d /run/systemd/system ]]; }

echo "[1/7] Instalando pacotes..."
export DEBIAN_FRONTEND=noninteractive
if [[ "${SKIP_APT:-0}" != 1 ]]; then
  apt-get update -qq
  apt-get install -y -qq openssh-server vsftpd redis-server nginx python3-flask nftables >/dev/null
fi
ssh-keygen -A >/dev/null

echo "[2/7] Usuário de deploy com senha fraca (FICTÍCIA, apenas laboratório)..."
id deploy &>/dev/null || useradd -m -s /bin/bash deploy
echo 'deploy:deploy123' | chpasswd

echo "[3/7] SSH: login de root e autenticação por senha liberados..."
rm -f /etc/ssh/sshd_config.d/10-hardening.conf      # caso o lab esteja sendo resetado
cat > /etc/ssh/sshd_config.d/00-homolog-inseguro.conf <<'EOF'
# Configuração INSEGURA do laboratório (estado "antes")
PermitRootLogin yes
PasswordAuthentication yes
KbdInteractiveAuthentication yes
MaxAuthTries 6
LoginGraceTime 120
X11Forwarding yes
EOF

echo "[4/7] FTP (vsftpd) com login anônimo..."
mkdir -p /srv/ftp
echo "Arquivos de homologação - acesso anônimo" > /srv/ftp/LEIA-ME.txt
cat > /etc/vsftpd.conf <<'EOF'
listen=YES
listen_ipv6=NO
anonymous_enable=YES
anon_root=/srv/ftp
local_enable=YES
write_enable=NO
dirmessage_enable=YES
xferlog_enable=YES
connect_from_port_20=YES
secure_chroot_dir=/var/run/vsftpd/empty
pam_service_name=vsftpd
ssl_enable=NO
EOF
mkdir -p /var/run/vsftpd/empty

echo "[5/7] Redis exposto na rede, sem senha..."
sed -i -E 's/^bind .*/bind 0.0.0.0/; s/^protected-mode .*/protected-mode no/; s/^#? ?requirepass .*/# requirepass (desativado)/' /etc/redis/redis.conf

echo "[6/7] Aplicação Flask em modo debug + servidor de arquivos esquecido..."
mkdir -p "$APP_DIR" "$COMPART"
cp "$DIR/app/app.py" "$APP_DIR/app.py"
# "Esqueceram" um servidor de arquivos aberto com segredos (todos FICTÍCIOS)
cat > "$COMPART/.env" <<'EOF'
# Valores fictícios criados para o laboratório
DB_HOST=127.0.0.1
DB_USER=app_homolog
DB_PASSWORD=senha_ficticia_lab_123
REDIS_URL=redis://192.168.56.10:6379/0
EOF
echo "-- dump fictício gerado para o laboratório" > "$COMPART/backup_banco.sql"

cat > /etc/systemd/system/app-homolog.service <<EOF
[Unit]
Description=Aplicacao de homologacao (Flask)
After=network.target
[Service]
Environment=APP_HOST=0.0.0.0 APP_PORT=5000 APP_DEBUG=1
ExecStart=/usr/bin/python3 $APP_DIR/app.py
Restart=on-failure
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/arquivos-homolog.service <<EOF
[Unit]
Description=Servidor de arquivos temporario (esquecido)
After=network.target
[Service]
ExecStart=/usr/bin/python3 -m http.server 8000 --directory $COMPART
Restart=on-failure
[Install]
WantedBy=multi-user.target
EOF

# nginx com a página padrão (e versão exposta, comportamento de fábrica)
cat > /etc/nginx/sites-available/default <<'EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    root /var/www/html;
    index index.html index.nginx-debian.html;
    server_name _;
    location / { try_files $uri $uri/ =404; }
}
EOF
# Sem firewall no estado inicial (caso o lab esteja sendo resetado)
if command -v nft >/dev/null; then nft flush ruleset; fi

# Compatibilidade: em hosts sem IPv6, o nginx não sobe com "listen [::]:80"
[[ -e /proc/net/if_inet6 ]] || sed -i '/listen \[::\]:80/d' /etc/nginx/sites-available/default

echo "[7/7] Subindo serviços..."
if tem_systemd; then
  systemctl daemon-reload
  systemctl enable --now ssh vsftpd redis-server nginx app-homolog arquivos-homolog
  systemctl restart ssh vsftpd redis-server nginx app-homolog arquivos-homolog
else
  # Modo sem systemd (usado para gerar as evidências em ambiente isolado)
  mkdir -p /run/sshd
  pkill -x sshd || true;            /usr/sbin/sshd
  pkill -x vsftpd || true;          setsid /usr/sbin/vsftpd /etc/vsftpd.conf &>/dev/null &
  pkill -x redis-server || true; sleep 1
  redis-server /etc/redis/redis.conf --daemonize yes
  nginx -s stop &>/dev/null || true; sleep 1; nginx
  pkill -f "$APP_DIR/app.py" || true
  APP_HOST=0.0.0.0 APP_PORT=5000 APP_DEBUG=1 setsid /usr/bin/python3 "$APP_DIR/app.py" &>/tmp/app-homolog.log &
  pkill -f "http.server 8000" || true
  setsid /usr/bin/python3 -m http.server 8000 --directory "$COMPART" &>/tmp/arquivos-homolog.log &
fi
sleep 2
echo
echo "Laboratório no estado INICIAL. Portas em escuta:"
ss -tulpn | awk 'NR==1 || /LISTEN|UNCONN/' | grep -vE '127\.0\.0\.(53|54)' || true
