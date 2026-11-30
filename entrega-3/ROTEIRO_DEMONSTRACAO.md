# Roteiro da demonstração ao vivo — Entrega 3

Tempo total: **~5 minutos**. Só comandos rápidos ao vivo. A varredura completa das 65.535 portas fica nas evidências, porque depois do firewall ela leva alguns minutos.

## Antes da aula (em casa)

- [ ] Rodar o passo a passo completo do `README.md` da branch uma vez, até o `verificar_resultados.sh` mostrar tudo OK.
- [ ] Voltar o alvo ao estado inseguro: `sudo bash lab/01_setup_homologacao.sh`.
- [ ] Copiar a chave pública para o alvo **enquanto ainda aceita senha**:
      `scp ~/.ssh/lab_ed25519.pub deploy@192.168.56.10:/tmp/` (senha `deploy123`).
- [ ] Anotar o `ADMIN_IP` correto: `192.168.56.1` (opção A) ou `192.168.56.20` (opção B).
- [ ] Testar a rede: `ping -c2 192.168.56.10`.

## Na hora, deixar aberto

1. **Console da VM alvo** (janela do VirtualBox, logado, dentro de `entrega-3/`).
2. **Terminal da máquina de varredura** (dentro de `entrega-3/`, fonte grande).
3. **Relatório** aberto na tabela de riscos (seção 5).

## Sequência

| # | Onde | Comando | O que falar |
|---|---|---|---|
| 1 | Varredura | `sudo nmap -sS -sV -p 21,22,80,5000,6379,8000 192.168.56.10` | "Seis serviços expostos. Só o site e o SSH são necessários." |
| 2 | Varredura | `curl http://192.168.56.10:8000/.env` | "Um servidor de arquivos esquecido entrega a senha do banco para qualquer um." |
| 3 | Varredura | `redis-cli -h 192.168.56.10 ping` | "PONG: o Redis responde sem senha para qualquer máquina da rede." |
| 4 | Varredura | `ssh deploy@192.168.56.10` → digitar `deploy123` → `exit` | "O SSH aceita senha, e a senha é fraca." |
| 5 | Alvo | `sudo ADMIN_IP=<IP anotado> PUBKEY=/tmp/lab_ed25519.pub bash lab/02_hardening.sh` | Explicar as etapas [1/7] a [7/7] enquanto rodam. |
| 6 | Varredura | repetir o comando 1 | "Agora só 22 e 80 abertas; o resto está filtrado pelo firewall." |
| 7 | Varredura | `curl --max-time 5 http://192.168.56.10:8000/.env` | "O mesmo comando não responde mais." |
| 8 | Varredura | `ssh deploy@192.168.56.10` | "Permission denied (publickey): senha não entra mais." |
| 9 | Varredura | `ssh -i ~/.ssh/lab_ed25519 deploy@192.168.56.10` → `exit` | "Com a chave do administrador, entra." |
| 10 | Varredura | `bash scan/verificar_resultados.sh` | "Este script confere os resultados da varredura completa: 14 verificações, todas OK." |

## Fala de abertura (20 s)

"Precisávamos descobrir o que um servidor de homologação expõe na rede. Montamos uma VM isolada, configurada com os erros comuns desse tipo de ambiente. Registramos autorização e escopo e varremos com o Nmap em seis fases, do geral para o específico. Depois corrigimos e varremos de novo."

## Fala de fechamento (15 s)

"De seis portas, ficaram duas. Para um usuário comum da rede, sobrou só a 80. Ainda faltam HTTPS e fail2ban, que estão nas melhorias. A varredura mostra o que está exposto, mas não garante que o que sobrou está livre de falhas: isso é a Entrega 4."

## Se algo der errado

| Problema | Saída |
|---|---|
| Rede não responde | Mostrar `evidencias/antes/` e `evidencias/depois/` e a tabela do relatório |
| SSH bloqueado depois do hardening | Continuar pelo console do alvo; `ADMIN_IP` estava errado |
| Nmap demorando | Confirmar que está usando a lista de 6 portas, não `-p-` |
| Precisa repetir | `sudo bash lab/01_setup_homologacao.sh` no alvo volta ao estado inicial |

## Perguntas prováveis

- **Por que não fecharam o SSH?** Porque é o canal de administração. A correção foi limitar quem chega (só o IP do admin) e como se autentica (só chave).
- **Por que não trocaram a porta do SSH?** Porque a varredura de todas as portas (`-p-`) acha o serviço em qualquer porta. Isso esconde, mas não protege.
- **Por que chave e não senha?** Senha pode ser adivinhada, reaproveitada ou vazada, e permite força bruta.
- **Qual a diferença entre closed e filtered?** Closed é quando a máquina responde "não há nada aqui". Filtered é quando o firewall descarta o pacote sem responder.
- **Por que a 5000 aparece como upnp?** Esse é só o nome padrão da porta. A detecção de versão (`-sV`) mostrou que era o Flask/Werkzeug.
- **Varreram algo fora do laboratório?** Não. O escopo está no termo assinado, e o script recusa qualquer IP fora de 192.168.56.0/24.
