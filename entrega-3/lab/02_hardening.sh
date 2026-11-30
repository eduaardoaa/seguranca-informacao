#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Redução da superfície de ataque (estado CORRIGIDO)
#
# Aplica as recomendações do relatório na VM de homologação:
#   1. Desliga FTP (vsftpd)            -> transferência passa a ser via SFTP/SSH
#   2. Endurece o SSH                  -> só chave pública, sem root, só "deploy"
#   3. Redis só em localhost + senha   -> protected-mode ligado
#   4. Flask sem debug, atrás do nginx -> app escuta só em 127.0.0.1:5000
#   5. Remove o servidor de arquivos   -> segredos movidos para quarentena
#   6. nginx sem versão + cabeçalhos   -> server_tokens off
#   7. Firewall nftables (default drop)-> 80 para a rede do lab, 22 só do admin
#
# Uso:  sudo ADMIN_IP=192.168.56.1 PUBKEY=/caminho/id_ed25519.pub bash 02_hardening.sh
#   ADMIN_IP  IP da máquina de administração (única autorizada no SSH)
#   PUBKEY    chave pública que o usuário deploy usará para entrar via SSH
# =============================================================================
set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Rode como root (sudo)."; exit 1; }
ADMIN_IP="${ADMIN_IP:-192.168.56.1}"
REDE_LAB="${REDE_LAB:-192.168.56.0/24}"
PUBKEY="${PUBKEY:-}"
[[ -n "$PUBKEY" && -f "$PUBKEY" ]] || {
  echo "Informe PUBKEY=<arquivo .pub>. Sem chave, desligar a senha trancaria o acesso."; exit 1; }

APP_DIR=/opt/app-homolog
COMPART=/srv/compartilhado
tem_systemd() { [[ -d /run/systemd/system ]]; }

echo "[1/7] Desligando FTP..."
if tem_systemd; then systemctl disable --now vsftpd || true; else pkill -x vsftpd || true; fi
sed -i 's/^anonymous_enable=.*/anonymous_enable=NO/' /etc/vsftpd.conf

echo "[2/7] Endurecendo o SSH..."
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
install -m 600 -o deploy -g deploy "$PUBKEY" /home/deploy/.ssh/authorized_keys
passwd -l deploy >/dev/null                      # senha fraca deixa de valer
rm -f /etc/ssh/sshd_config.d/00-homolog-inseguro.conf
cat > /etc/ssh/sshd_config.d/10-hardening.conf <<'EOF'
# Autenticação: somente chave pública, sem root, somente o usuário de deploy
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AuthenticationMethods publickey
PermitEmptyPasswords no
AllowUsers deploy
# Limites contra força bruta e sessões ociosas
MaxAuthTries 3
LoginGraceTime 30
MaxStartups 10:30:60
ClientAliveInterval 300
ClientAliveCountMax 2
# Recursos desnecessários
X11Forwarding no
AllowAgentForwarding no
PermitTunnel no
# Criptografia: somente algoritmos modernos
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256,curve25519-sha256@libssh.org
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-gcm@openssh.com
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
HostKeyAlgorithms ssh-ed25519,rsa-sha2-512,rsa-sha2-256
LogLevel VERBOSE
EOF
sshd -t                                           # valida antes de reiniciar
if tem_systemd; then systemctl restart ssh; else pkill -x sshd || true; mkdir -p /run/sshd; /usr/sbin/sshd; fi

echo "[3/7] Redis apenas local e com senha..."
REDIS_PASS="$(openssl rand -hex 24)"
install -m 600 /dev/null /root/redis.pass && echo "$REDIS_PASS" > /root/redis.pass
sed -i -E "s/^bind .*/bind 127.0.0.1 -::1/; s/^protected-mode .*/protected-mode yes/; s/^#? ?requirepass .*/requirepass $REDIS_PASS/" /etc/redis/redis.conf
grep -q '^requirepass' /etc/redis/redis.conf || echo "requirepass $REDIS_PASS" >> /etc/redis/redis.conf
if tem_systemd; then systemctl restart redis-server; else
  pkill -x redis-server || true; sleep 1; redis-server /etc/redis/redis.conf --daemonize yes; fi

echo "[4/7] Aplicação sem debug, só em localhost..."
sed -i 's/^Environment=.*/Environment=APP_HOST=127.0.0.1 APP_PORT=5000 APP_DEBUG=0/' /etc/systemd/system/app-homolog.service
if tem_systemd; then systemctl daemon-reload; systemctl restart app-homolog; else
  pkill -f "$APP_DIR/app.py" || true
  APP_HOST=127.0.0.1 APP_PORT=5000 APP_DEBUG=0 setsid /usr/bin/python3 "$APP_DIR/app.py" &>/tmp/app-homolog.log & fi

echo "[5/7] Removendo servidor de arquivos e isolando segredos..."
if tem_systemd; then systemctl disable --now arquivos-homolog || true; else pkill -f "http.server 8000" || true; fi
install -d -m 700 /root/quarentena
mv -f "$COMPART"/.env "$COMPART"/backup_banco.sql /root/quarentena/ 2>/dev/null || true

echo "[6/7] nginx como proxy reverso, sem versão e com cabeçalhos..."
cat > /etc/nginx/sites-available/default <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    server_tokens off;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "no-referrer" always;
    add_header Content-Security-Policy "default-src 'self'" always;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF
nginx -t 2>/dev/null
if tem_systemd; then systemctl reload nginx; else nginx -s reload; fi

echo "[7/7] Firewall nftables (política padrão: descartar)..."
cat > /etc/nftables.conf <<EOF
#!/usr/sbin/nft -f
flush ruleset
table inet filtro {
  chain entrada {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    ip saddr $REDE_LAB tcp dport 80 accept
    ip saddr $ADMIN_IP tcp dport 22 ct state new limit rate 20/minute burst 20 packets accept
    log prefix "nft-drop: " level info limit rate 5/minute
  }
  chain encaminhamento { type filter hook forward priority 0; policy drop; }
  chain saida { type filter hook output priority 0; policy accept; }
}
EOF
nft -f /etc/nftables.conf
if tem_systemd; then systemctl enable nftables >/dev/null; fi

sleep 2
echo
echo "Hardening aplicado. Portas em escuta agora:"
ss -tulpn | awk 'NR==1 || /LISTEN|UNCONN/' | grep -vE '127\.0\.0\.(53|54)' || true
echo
echo "Regras ativas do firewall:"; nft list ruleset
