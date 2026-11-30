# Termo de autorização e escopo — Entrega 3 (Varredura de portas e serviços)

**Disciplina:** Segurança da Informação — Universidade Tiradentes (Unit)
**Docente:** Ana Carla do Nascimento Santos
**Equipe:** Gabriel Lima de Carvalho, Eduardo Andrade Almeida, Hyago Oliveira Costa
**Data da execução:** ___/___/2026

## 1. Autorização

Os integrantes da equipe declaram que:

1. A máquina-alvo é uma máquina virtual **criada e administrada pela própria equipe** exclusivamente para este trabalho, sem dados reais.
2. A varredura foi realizada **somente** dentro da rede isolada do laboratório (host-only), sem roteamento para a internet ou para a rede da Unit.
3. Nenhum serviço de terceiros, IP público ou rede compartilhada foi varrido.
4. Todas as credenciais e “segredos” presentes no ambiente são **fictícios** e foram criados para o exercício.

| Papel | Nome | Assinatura |
|---|---|---|
| Responsável pelo ambiente (dono da VM) | | |
| Executor da varredura | | |
| Revisor | | |

## 2. Escopo

| Item | Dentro do escopo | Fora do escopo |
|---|---|---|
| Rede | `192.168.56.0/24` (host-only do VirtualBox) | Qualquer outra rede, Wi-Fi da Unit/casa, internet |
| Alvo | `192.168.56.10` — VM “homolog” (Ubuntu Server 24.04) | Máquina hospedeira e demais VMs |
| Origem (administração) | `192.168.56.1` — máquina hospedeira da equipe | — |
| Origem (rede “externa” simulada) | `192.168.56.50` — segundo host do laboratório | — |
| Técnicas | Descoberta de hosts (`-sn`), SYN scan TCP, UDP top 100, detecção de versão e SO, scripts NSE da categoria *safe* | Força bruta, exploração, negação de serviço, scripts das categorias *intrusive*, *exploit*, *dos*, *brute* |
| Janela | Data acima, horários registrados em `evidencias/*/comandos_executados.log` | — |

## 3. Salvaguardas técnicas

- O script `scan/varredura.sh` **recusa** qualquer alvo fora de `192.168.56.0/24`.
- A única tentativa de autenticação é um login SSH com a senha fictícia do laboratório, para confirmar o achado de autenticação por senha.
- Os comandos e horários de cada fase ficam registrados em `comandos_executados.log`.
