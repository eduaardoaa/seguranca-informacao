#!/usr/bin/env bash
# =============================================================================
# Entrega 3 - Evidências coletadas DENTRO da VM alvo (visão "de dentro")
# Complementa a varredura externa: o que está escutando, a configuração efetiva
# do SSH, as impressões das chaves de host e as regras de firewall carregadas.
# Uso:  sudo bash 03_coletar_evidencias_alvo.sh <rotulo>   (antes | depois)
# =============================================================================
set -uo pipefail
ROTULO="${1:?informe o rótulo: antes | depois}"
SAIDA="$(cd "$(dirname "$0")/.." && pwd)/evidencias/$ROTULO"
mkdir -p "$SAIDA"
ss -tulpn                                   > "$SAIDA/0_portas_em_escuta_no_alvo.txt"
sshd -T 2>/dev/null | grep -E '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|authenticationmethods|allowusers|maxauthtries|logingracetime|x11forwarding|ciphers|macs|kexalgorithms) ' \
                                            > "$SAIDA/0_sshd_config_efetiva.txt"
nft list ruleset 2>/dev/null                > "$SAIDA/0_regras_firewall.txt"
[[ -s "$SAIDA/0_regras_firewall.txt" ]] || echo "(nenhuma regra de firewall carregada)" > "$SAIDA/0_regras_firewall.txt"
for k in /etc/ssh/ssh_host_*_key.pub; do ssh-keygen -lf "$k"; done \
                                            > "$SAIDA/0_impressoes_chaves_host.txt"
echo "Evidências internas salvas em $SAIDA"
