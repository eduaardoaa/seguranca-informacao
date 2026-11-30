#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Varredura controlada com Nmap
#
# Executa as 5 fases da varredura contra o alvo autorizado e salva tudo em
# evidencias/<rotulo>/ nos formatos .nmap (texto), .xml e .gnmap (-oA).
#
# Uso:  sudo bash varredura.sh <rotulo> [alvo] [rede]
#   rotulo  pasta de saída, ex.: antes | depois
#   alvo    padrão 192.168.56.10 (VM de homologação)
#   rede    padrão 192.168.56.0/24 (rede host-only do laboratório)
#
# ESCOPO: só execute contra a rede do laboratório descrita em
# AUTORIZACAO_E_ESCOPO.md. O script recusa alvos fora de 192.168.56.0/24.
# =============================================================================
set -euo pipefail

ROTULO="${1:?informe o rótulo: antes | depois}"
ALVO="${2:-192.168.56.10}"
REDE="${3:-192.168.56.0/24}"

# Trava de escopo: impede varrer algo fora do laboratório por engano.
# Alvo = um único IP de 192.168.56.0/24; rede = sub-rede /24 ou menor dentro dela.
[[ "$ALVO" =~ ^192\.168\.56\.([0-9]{1,3})$ ]] && (( BASH_REMATCH[1] <= 255 )) \
  || { echo "Fora do escopo autorizado: $ALVO"; exit 1; }
[[ "$REDE" =~ ^192\.168\.56\.([0-9]{1,3})/([0-9]{1,2})$ ]] \
  && (( BASH_REMATCH[1] <= 255 && BASH_REMATCH[2] >= 24 && BASH_REMATCH[2] <= 32 )) \
  || { echo "Fora do escopo autorizado: $REDE"; exit 1; }
[[ $EUID -eq 0 ]] || { echo "Rode como root (SYN scan, UDP e -O exigem privilégio)."; exit 1; }

SAIDA="$(cd "$(dirname "$0")/.." && pwd)/evidencias/$ROTULO"
mkdir -p "$SAIDA"
LOG="$SAIDA/comandos_executados.log"
: > "$LOG"

rodar() {                       # registra data, comando e executa
  echo "[$(date '+%F %T %z')] $*" | tee -a "$LOG"
  "$@"
  echo
}

echo "== Fase 1: descoberta de hosts ativos na rede do laboratório =="
rodar nmap -sn -n "$REDE" -oA "$SAIDA/1_descoberta_hosts"

echo "== Fase 2: todas as 65.535 portas TCP (SYN scan) =="
rodar nmap -sS -p- -n -Pn -T4 --min-rate 1000 --max-retries 2 --reason "$ALVO" -oA "$SAIDA/2_portas_tcp_todas"

PORTAS=$(grep -oE '[0-9]+/open' "$SAIDA/2_portas_tcp_todas.gnmap" | cut -d/ -f1 | paste -sd, -)
echo "Portas TCP abertas: ${PORTAS:-nenhuma}"

if [[ -n "$PORTAS" ]]; then
  echo "== Fase 3: versão dos serviços, scripts padrão e sistema operacional =="
  rodar nmap -sV -sC -O -n -Pn -p "$PORTAS" --reason "$ALVO" -oA "$SAIDA/3_servicos_versoes"
fi

echo "== Fase 4: 100 portas UDP mais comuns =="
rodar nmap -sU --top-ports 100 -n -Pn -T4 --max-retries 2 --reason "$ALVO" -oA "$SAIDA/4_portas_udp_top100"

echo "== Fase 5: análise do SSH (algoritmos, métodos de autenticação, chaves) =="
rodar nmap -p 22 -n -Pn --script ssh2-enum-algos,ssh-auth-methods,ssh-hostkey \
  --script-args ssh.user=deploy "$ALVO" -oA "$SAIDA/5_ssh_analise"

echo "== Fase 6: confirmação de achados com scripts NSE específicos (categoria safe) =="
rodar nmap -n -Pn -p 21,80,5000,6379,8000 \
  --script ftp-anon,redis-info,http-headers,http-title,http-ls,http-enum "$ALVO" \
  -oA "$SAIDA/6_confirmacao_achados"

echo "Evidências salvas em: $SAIDA"
