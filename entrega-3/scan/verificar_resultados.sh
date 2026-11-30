#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Verificação automática dos resultados
# Lê as evidências geradas e confere se o hardening teve o efeito esperado.
# Saída: uma linha OK/FALHOU por verificação; código de saída 1 se algo falhar.
# Uso:  bash verificar_resultados.sh
# =============================================================================
set -uo pipefail
EV="$(cd "$(dirname "$0")/.." && pwd)/evidencias"
falhas=0

portas_abertas() {            # lista ordenada de portas TCP abertas num .gnmap
  grep -oE '[0-9]+/open/tcp' "$1" 2>/dev/null | cut -d/ -f1 | sort -n | paste -sd, -
}
confere() {                   # descrição, obtido, esperado
  if [[ "$2" == "$3" ]]; then printf 'OK      %s (%s)\n' "$1" "$2"
  else printf 'FALHOU  %s: obtido "%s", esperado "%s"\n' "$1" "$2" "$3"; falhas=$((falhas+1)); fi
}
contem() {                    # descrição, arquivo, texto esperado
  if grep -qF -- "$3" "$2" 2>/dev/null; then printf 'OK      %s\n' "$1"
  else printf 'FALHOU  %s: "%s" não encontrado em %s\n' "$1" "$3" "${2#$EV/}"; falhas=$((falhas+1)); fi
}
nao_contem() {
  if ! grep -qF -- "$3" "$2" 2>/dev/null && [[ -f "$2" ]]; then printf 'OK      %s\n' "$1"
  else printf 'FALHOU  %s: "%s" ainda aparece em %s\n' "$1" "$3" "${2#$EV/}"; falhas=$((falhas+1)); fi
}

echo "== Estado inicial (antes) =="
confere "Portas TCP abertas antes"                 "$(portas_abertas "$EV/antes/2_portas_tcp_todas.gnmap")" "21,22,80,5000,6379,8000"
contem  "FTP anônimo detectado pelo Nmap"          "$EV/antes/6_confirmacao_achados.nmap" "Anonymous FTP login allowed"
contem  "SSH aceitava senha"                       "$EV/antes/5_ssh_analise.nmap" "password"
contem  "Login SSH por senha funcionava"           "$EV/antes/7_validacao_manual.txt" "LOGIN_POR_SENHA_ACEITO"
contem  ".env exposto na porta 8000"               "$EV/antes/7_validacao_manual.txt" "DB_PASSWORD="

echo "== Após o hardening, visto pela máquina de administração =="
confere "Portas TCP abertas depois (admin)"        "$(portas_abertas "$EV/depois/2_portas_tcp_todas.gnmap")" "22,80"
contem  "SSH só aceita chave pública"              "$EV/depois/5_ssh_analise.nmap" "publickey"
nao_contem "SSH não oferece mais senha"            "$EV/depois/5_ssh_analise.nmap" "password"
contem  "Login por senha negado"                   "$EV/depois/7_validacao_manual.txt" "Permission denied (publickey)"
contem  "Login por chave funciona"                 "$EV/depois/7_validacao_manual.txt" "LOGIN_POR_CHAVE_OK"
nao_contem "nginx não expõe mais a versão"         "$EV/depois/6_confirmacao_achados.nmap" "nginx/1."
nao_contem ".env não é mais acessível"             "$EV/depois/7_validacao_manual.txt" "DB_PASSWORD="

echo "== Após o hardening, visto por um host comum da rede =="
confere "Portas TCP abertas depois (host comum)"   "$(portas_abertas "$EV/depois_host_externo/2_portas_tcp_todas.gnmap")" "80"

echo
if (( falhas == 0 )); then echo "RESULTADO: todas as verificações passaram."; exit 0
else echo "RESULTADO: $falhas verificação(ões) falharam."; exit 1; fi
