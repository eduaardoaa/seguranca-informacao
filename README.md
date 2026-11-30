# Entrega 3 — Varredura de portas e serviços

**Disciplina:** Segurança da Informação — Unit  
**Equipe:** Eduardo Andrade Almeida, Gabriel Lima de Carvalho e Hyago Oliveira Costa  
**Docente:** Ana Carla do Nascimento Santos

Esta entrega fica em `entrega-3/`. **Todos os comandos deste README são executados dentro dessa pasta.**

**Situação-problema:** a equipe precisa avaliar quais serviços de um ambiente de homologação estão expostos.

Montamos uma VM de homologação **propositalmente mal configurada**, varremos com Nmap, classificamos cada porta por necessidade × exposição, aplicamos o hardening e varremos de novo para provar a redução da superfície de ataque.

## Resultado em uma linha

| | Portas TCP abertas (visão do admin) | Visão de um host comum da rede |
|---|---|---|
| **Antes** | 21, 22, 80, 5000, 6379, 8000 (6 serviços) | as mesmas 6 |
| **Depois** | 22, 80 | **só 80** (SSH filtrado pelo firewall) |

## Estrutura

```
entrega-3/
├── AUTORIZACAO_E_ESCOPO.md        # termo de autorização e escopo (assinar)
├── ROTEIRO_DEMONSTRACAO.md        # roteiro da apresentação ao vivo
├── lab/
│   ├── 01_setup_homologacao.sh    # sobe o ambiente INSEGURO (estado "antes")
│   ├── 02_hardening.sh            # aplica as correções (estado "depois")
│   ├── 03_coletar_evidencias_alvo.sh  # ss, sshd -T e firewall, de dentro da VM
│   └── app/app.py                 # aplicação Flask usada como alvo
├── scan/
│   ├── varredura.sh               # 6 fases de Nmap, com trava de escopo
│   ├── validacao_manual.sh        # confirma cada achado com curl/redis-cli/ssh
│   └── verificar_resultados.sh    # 14 verificações automáticas (OK/FALHOU)
└── evidencias/
    ├── antes/                     # .nmap .xml .gnmap + logs com data/hora
    ├── depois/                    # mesma varredura após o hardening (host admin)
    ├── depois_host_externo/       # mesma varredura a partir do host comum
    ├── saida_hardening.txt
    ├── comparativo_ndiff_antes_depois.txt
    └── 8_verificacao_automatica.txt
```

## Laboratório

Rede **host-only** do VirtualBox (`192.168.56.0/24`), sem acesso à internet durante a varredura. São três papéis:

| Papel | O que faz | IP |
|---|---|---|
| **Alvo** | VM `homolog`, Ubuntu Server 24.04 | 192.168.56.10 |
| **Máquina de varredura (admin)** | roda o Nmap e administra o alvo; única autorizada no SSH depois do hardening | ver opções abaixo |
| **Host comum** | simula um usuário qualquer da rede, para medir o que ele enxerga depois do firewall | ver opções abaixo |

Escolha a opção que combina com o computador de vocês:

| | Opção A — hospedeira Linux | Opção B — hospedeira Windows |
|---|---|---|
| Máquina de varredura | a própria hospedeira, **192.168.56.1** | uma 2ª VM Ubuntu/Kali, **192.168.56.20** |
| Host comum | uma 3ª VM, 192.168.56.50 (opcional) | a própria hospedeira Windows, 192.168.56.1, com Nmap para Windows |
| `ADMIN_IP` no hardening | `192.168.56.1` | `192.168.56.20` |

> Na opção B, troque os IPs de administrador e de host comum também no [`AUTORIZACAO_E_ESCOPO.md`](entrega-3/AUTORIZACAO_E_ESCOPO.md) e no relatório.

## Passo a passo completo

> Cada execução sobrescreve os arquivos da pasta `evidencias/` com o rótulo usado (antes, depois...).

### Passo 0 — Criar a rede e as VMs (uma vez só)

1. **VirtualBox → Arquivo → Ferramentas → Gerenciador de Rede → Redes Host-only.** Confira se existe uma rede `192.168.56.1/24`. Se não existir, crie uma. **Desmarque o servidor DHCP**, porque os IPs serão fixos.
2. **Crie a VM alvo** (Ubuntu Server 24.04, 2 GB de RAM, 15 GB de disco) com **dois adaptadores de rede**:
   - Adaptador 1: **NAT**, para ter internet e instalar os pacotes;
   - Adaptador 2: **Placa de rede exclusiva de hospedeiro (host-only)**, na rede do item 1.
3. Instale o Ubuntu normalmente, criando o seu usuário (ex.: `aluno`). Não precisa marcar nada na tela de pacotes.
4. **Fixe o IP do alvo** na interface host-only. Descubra o nome dela com `ip -br link` (normalmente `enp0s8`) e crie o arquivo:
   ```bash
   sudo tee /etc/netplan/60-lab.yaml >/dev/null <<'EOF'
   network:
     version: 2
     ethernets:
       enp0s8:
         dhcp4: false
         addresses: [192.168.56.10/24]
   EOF
   sudo chmod 600 /etc/netplan/60-lab.yaml && sudo netplan apply
   ip -br addr show enp0s8        # deve mostrar 192.168.56.10/24
   ```
5. **Só na opção B:** crie a VM de varredura do mesmo jeito (dois adaptadores) e fixe o IP **192.168.56.20**. Depois instale o Nmap para Windows na hospedeira (nmap.org/download).
6. **Coloque o projeto nas máquinas Linux** (branch `entrega-3`):
   ```bash
   sudo apt update && sudo apt install -y git
   git clone -b entrega-3 https://github.com/eduaardoaa/seguranca-informacao.git
   cd seguranca-informacao/entrega-3
   ```
7. **Instale as ferramentas na máquina de varredura:**
   ```bash
   sudo apt install -y nmap ndiff curl redis-tools openssh-client sshpass
   ```
8. **Teste a rede:** da máquina de varredura, `ping -c2 192.168.56.10` deve responder.

### Passo 1 — Subir o ambiente inseguro (no alvo, ainda com internet)

```bash
sudo bash lab/01_setup_homologacao.sh          # instala e configura tudo (~2 min)
sudo bash lab/03_coletar_evidencias_alvo.sh antes
```

O script termina listando as portas em escuta: 21, 22, 80, 5000, 6379 e 8000.
A partir daqui, se quiser, desligue o Adaptador 1 (NAT) da VM para isolar o laboratório.

### Passo 2 — Varredura "antes" (na máquina de varredura)

```bash
sudo bash scan/varredura.sh antes              # ~1 a 3 min
bash scan/validacao_manual.sh antes            # mostra o .env, o Redis e o login por senha
```

### Passo 3 — Preparar a chave do administrador (na máquina de varredura)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/lab_ed25519    # pode deixar a senha da chave em branco no lab
scp ~/.ssh/lab_ed25519.pub deploy@192.168.56.10:/tmp/    # senha do lab: deploy123
```

Faça isso **antes** do hardening, porque depois dele o SSH não aceita mais senha.

### Passo 4 — Hardening (no alvo, pelo console da VM, não por SSH)

```bash
sudo ADMIN_IP=192.168.56.1 PUBKEY=/tmp/lab_ed25519.pub bash lab/02_hardening.sh     # opção A
sudo ADMIN_IP=192.168.56.20 PUBKEY=/tmp/lab_ed25519.pub bash lab/02_hardening.sh    # opção B
sudo bash lab/03_coletar_evidencias_alvo.sh depois
```

Se o `ADMIN_IP` estiver errado, o SSH fica bloqueado para a máquina de varredura. Para recomeçar, rode o Passo 1 de novo.

### Passo 5 — Varredura "depois" (na máquina de varredura)

```bash
sudo bash scan/varredura.sh depois             # ~3 a 5 min: portas filtradas demoram mais
SSH_KEY=~/.ssh/lab_ed25519 bash scan/validacao_manual.sh depois
ndiff evidencias/antes/2_portas_tcp_todas.xml evidencias/depois/2_portas_tcp_todas.xml \
  | tee evidencias/comparativo_ndiff_antes_depois.txt
```

### Passo 6 — Visão do host comum

- **Opção A (3ª VM Linux, 192.168.56.50):** `sudo bash scan/varredura.sh depois_host_externo`.
- **Opção B (hospedeira Windows):** no Prompt de Comando como administrador, dentro de uma pasta `depois_host_externo`:
  ```
  nmap -sS -p- -n -Pn -T4 --min-rate 1000 --max-retries 2 --reason 192.168.56.10 -oA 2_portas_tcp_todas
  ```

Nos dois casos, copie a pasta `depois_host_externo` para `evidencias/` da máquina de varredura (pasta compartilhada do VirtualBox, pendrive ou `scp`). O resultado esperado é só a porta **80** aberta.

### Passo 7 — Juntar as evidências do alvo e verificar

Os arquivos `0_*` (visão de dentro do alvo) ficam no alvo. Copie-os para a máquina de varredura usando o usuário `deploy` e a chave.

No **alvo**:
```bash
sudo cp -r evidencias /home/deploy/evidencias_alvo && sudo chown -R deploy: /home/deploy/evidencias_alvo
```

Na **máquina de varredura**:
```bash
scp -i ~/.ssh/lab_ed25519 -r deploy@192.168.56.10:evidencias_alvo/antes deploy@192.168.56.10:evidencias_alvo/depois evidencias/
bash scan/verificar_resultados.sh | tee evidencias/8_verificacao_automatica.txt
```

O resultado esperado termina com `RESULTADO: todas as verificações passaram.`
Se faltar só a verificação do host comum, a pasta do Passo 6 não foi copiada.

### Repetir do zero

Rodar `sudo bash lab/01_setup_homologacao.sh` de novo no alvo desfaz o hardening e volta ao estado inicial (útil para ensaiar ou gravar o vídeo). Para a apresentação ao vivo, siga o [`ROTEIRO_DEMONSTRACAO.md`](entrega-3/ROTEIRO_DEMONSTRACAO.md).

### Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `ping 192.168.56.10` não responde | IP não fixado ou adaptador errado | Refaça o Passo 0, itens 2 e 4; confira com `ip -br addr` |
| `Fora do escopo autorizado` | alvo ou rede fora de 192.168.56.0/24 | Use os padrões, sem argumentos extras |
| `Rode como root` | varredura sem `sudo` | `sudo bash scan/varredura.sh ...` |
| Hardening pede `PUBKEY` | chave não copiada para `/tmp` | Refaça o Passo 3 **antes** do hardening |
| SSH com a chave dá timeout após o hardening | `ADMIN_IP` diferente do IP da máquina de varredura | No alvo: `sudo nft list ruleset` e refaça o Passo 4 com o IP certo |
| `apt` falha no Passo 1 | NAT desligado | Religue o Adaptador 1 até terminar a instalação |

## Fases da varredura (`scan/varredura.sh`)

| Fase | Comando | Objetivo |
|---|---|---|
| 1 | `nmap -sn -n 192.168.56.0/24` | descobrir hosts ativos |
| 2 | `nmap -sS -p- -n -Pn -T4 --min-rate 1000 --max-retries 2 --reason ALVO` | todas as 65.535 portas TCP |
| 3 | `nmap -sV -sC -O -n -Pn -p <abertas> --reason ALVO` | versão, scripts padrão e SO |
| 4 | `nmap -sU --top-ports 100 -n -Pn -T4 --max-retries 2 --reason ALVO` | UDP mais comuns |
| 5 | `nmap -p 22 --script ssh2-enum-algos,ssh-auth-methods,ssh-hostkey ALVO` | análise do SSH |
| 6 | `nmap -p 21,80,5000,6379,8000 --script ftp-anon,redis-info,http-headers,http-title,http-ls,http-enum ALVO` | confirmar achados (scripts *safe*) |

## Aviso

Os scripts de `lab/` abrem serviços vulneráveis **de propósito**. Execute-os só numa VM descartável na rede host-only. Todas as senhas e “segredos” do ambiente são fictícios. Ver [`AUTORIZACAO_E_ESCOPO.md`](entrega-3/AUTORIZACAO_E_ESCOPO.md).
