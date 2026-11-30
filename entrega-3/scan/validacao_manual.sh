#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Validação manual dos achados (complementa o Nmap)
# Confirma, com clientes comuns, que cada exposição é real. Nenhuma ação altera
# o alvo: apenas leitura e UMA tentativa de login com a senha fictícia do lab.
# Uso:  [SSH_KEY=~/.ssh/lab_ed25519] bash validacao_manual.sh <rotulo> [alvo]
# =============================================================================
set -uo pipefail
ROTULO="${1:?informe o rótulo: antes | depois}"
ALVO="${2:-192.168.56.10}"
[[ "$ALVO" =~ ^192\.168\.56\.([0-9]{1,3})$ ]] && (( BASH_REMATCH[1] <= 255 )) \
  || { echo "Fora do escopo autorizado: $ALVO"; exit 1; }
SAIDA="$(cd "$(dirname "$0")/.." && pwd)/evidencias/$ROTULO/7_validacao_manual.txt"
exec > >(tee "$SAIDA") 2>&1

teste() { echo; echo "### $1"; echo "\$ $2"; timeout 10 bash -c "$2"; echo "(código de saída: $?)"; }

echo "Validação manual - alvo $ALVO - $(date '+%F %T %z')"
teste "FTP anônimo (porta 21)"        "curl -s --max-time 5 ftp://$ALVO/ --user anonymous:teste@lab"
teste "Servidor de arquivos (8000)"   "curl -s --max-time 5 http://$ALVO:8000/.env"
teste "Redis sem senha (6379)"        "redis-cli -h $ALVO -p 6379 INFO server | head -5"
teste "Flask em modo debug (5000)"    "curl -s -o /dev/null -w 'Sem Host forjado: HTTP %{http_code}\n' --max-time 5 http://$ALVO:5000/console; curl -s --max-time 5 -H 'Host: 127.0.0.1:5000' http://$ALVO:5000/console | grep -oE '<title>[^<]+</title>|Console Locked' | sed 's/^/Com Host forjado: /'"
teste "Cabeçalhos HTTP (80)"          "curl -sI --max-time 5 http://$ALVO/"
teste "SSH aceita senha? (22)"        "sshpass -p deploy123 ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o PreferredAuthentications=password -o PubkeyAuthentication=no -o ConnectTimeout=5 deploy@$ALVO 'echo LOGIN_POR_SENHA_ACEITO'"
if [[ -n "${SSH_KEY:-}" ]]; then
  teste "SSH com chave pública do admin (22)" "ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 deploy@$ALVO 'echo LOGIN_POR_CHAVE_OK; id'"
  teste "SSH como root com a mesma chave (22)" "ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 root@$ALVO true"
fi
