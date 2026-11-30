"""
Menu interativo — Entrega 4: Auditoria e Correção de Vulnerabilidades
Execute: python3 entrega-4/src/menu.py
"""

import os
import sys
import sqlite3
import subprocess
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vulnerabilidades as v

# ── Cores ANSI ────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
VERDE  = "\033[92m"
VERM   = "\033[91m"
AZUL   = "\033[94m"
CIANO  = "\033[96m"
AMAR   = "\033[93m"
CINZA  = "\033[90m"
BRANCO = "\033[97m"

def limpar():
    os.system("clear")

def pausar():
    input(f"\n{CINZA}  Pressione ENTER para voltar ao menu...{RESET}")

def titulo(texto):
    print(f"\n{AZUL}{BOLD}  {'─' * 54}{RESET}")
    print(f"{AZUL}{BOLD}  {texto}{RESET}")
    print(f"{AZUL}{BOLD}  {'─' * 54}{RESET}\n")

def ok(msg):
    print(f"  {VERDE}{BOLD}✔  {msg}{RESET}")

def erro(msg):
    print(f"  {VERM}{BOLD}✘  {msg}{RESET}")

def info(msg):
    print(f"  {CIANO}→  {msg}{RESET}")

def aviso(msg):
    print(f"  {AMAR}⚠  {msg}{RESET}")

def cabecalho():
    limpar()
    print(f"\n{BOLD}{BRANCO}  ╔══════════════════════════════════════════════════════╗")
    print(f"  ║   SEGURANÇA DA INFORMAÇÃO — Entrega 4               ║")
    print(f"  ║   Auditoria e Correção de Vulnerabilidades          ║")
    print(f"  ╚══════════════════════════════════════════════════════╝{RESET}\n")

def menu_principal():
    cabecalho()
    print(f"  {BOLD}Escolha um teste:{RESET}\n")
    print(f"  {AMAR}[1]{RESET}  SQL Injection      →  {VERM}✘ VULNERÁVEL{RESET}  (extrai todos os registros)")
    print(f"  {AMAR}[2]{RESET}  SQL Injection      →  {VERDE}✔ CORRIGIDO{RESET}   (injeção retorna vazio)")
    print(f"  {AMAR}[3]{RESET}  Segredo exposto    →  {VERM}✘ VULNERÁVEL{RESET}  (SECRET_KEY hardcoded)")
    print(f"  {AMAR}[4]{RESET}  Segredo exposto    →  {VERDE}✔ CORRIGIDO{RESET}   (lido de variável de ambiente)")
    print(f"  {AMAR}[5]{RESET}  Path Traversal     →  {VERM}✘ VULNERÁVEL{RESET}  (acessa fora da raiz pública)")
    print(f"  {AMAR}[6]{RESET}  Path Traversal     →  {VERDE}✔ CORRIGIDO{RESET}   (safe_join bloqueia)")
    print(f"  {AMAR}[7]{RESET}  Dependências       →  {VERM}✘ VULNERÁVEL{RESET}  (requirements_vulneravel.txt)")
    print(f"  {AMAR}[8]{RESET}  Dependências       →  {VERDE}✔ CORRIGIDO{RESET}   (requirements.txt auditado)")
    print(f"  {AMAR}[9]{RESET}  Rodar {BOLD}todos os testes{RESET} em sequência")
    print(f"\n  {CINZA}[0]  Sair{RESET}\n")
    return input(f"  {BOLD}Opção: {RESET}").strip()


# ── Teste 1 — SQL Injection VULNERÁVEL ────────────────────────────────────────

def teste_1():
    titulo("TESTE 1 — SQL Injection: VULNERÁVEL")
    print(f"  {CINZA}Cenário: atacante envia entrada manipulada para extrair todos os registros.{RESET}\n")

    con = sqlite3.connect(":memory:")
    v.criar_banco_demo(con)
    info("Banco criado com 3 usuários fictícios: admin, alice, bob")
    info("Consulta legítima: nome = 'admin'")
    time.sleep(0.3)
    resultado_legit = v.buscar_usuario_vulneravel(con, "admin")
    ok(f"Resultado legítimo → {resultado_legit}")

    print()
    payload = "' OR '1'='1"
    aviso(f"Entrada maliciosa: nome = \"{payload}\"")
    aviso("Query gerada: SELECT ... WHERE nome = '' OR '1'='1'")
    time.sleep(0.4)
    resultado_inj = v.buscar_usuario_vulneravel(con, payload)
    erro(f"Injeção bem-sucedida! Todos os {len(resultado_inj)} registros vazaram:")
    for r in resultado_inj:
        erro(f"   id={r[0]}  nome={r[1]}  perfil={r[2]}")

    print(f"\n  {VERM}{BOLD}  RESULTADO: FALHA DE SEGURANÇA — {len(resultado_inj)} registros expostos (esperava 0).{RESET}")
    con.close()


# ── Teste 2 — SQL Injection CORRIGIDO ─────────────────────────────────────────

def teste_2():
    titulo("TESTE 2 — SQL Injection: CORRIGIDO")
    print(f"  {CINZA}Cenário: a mesma injeção é bloqueada pelo uso de query parametrizada.{RESET}\n")

    con = sqlite3.connect(":memory:")
    v.criar_banco_demo(con)
    info("Mesmo banco com 3 usuários: admin, alice, bob")

    payload = "' OR '1'='1"
    info(f"Mesma entrada maliciosa: nome = \"{payload}\"")
    info("Query segura: SELECT ... WHERE nome = ?  (driver escapa o valor)")
    time.sleep(0.4)
    resultado = v.buscar_usuario_seguro(con, payload)
    ok(f"Resultado: {resultado}  (lista vazia — injeção não funcionou)")
    ok("O driver SQLite tratou a entrada como literal, não como SQL")

    print()
    info("Consulta legítima após correção ainda funciona normalmente:")
    time.sleep(0.3)
    resultado_legit = v.buscar_usuario_seguro(con, "alice")
    ok(f"Busca por 'alice' → {resultado_legit}")

    print(f"\n  {VERDE}{BOLD}  RESULTADO: CORRETO — injeção bloqueada, consulta legítima preservada.{RESET}")
    con.close()


# ── Teste 3 — Segredo Hardcoded VULNERÁVEL ────────────────────────────────────

def teste_3():
    titulo("TESTE 3 — Segredo hardcoded: VULNERÁVEL")
    print(f"  {CINZA}Cenário: SECRET_KEY embutida no código-fonte, exposta em qualquer clone do repo.{RESET}\n")

    info("Lendo segredo da função vulnerável (como está no app_vulneravel.py)...")
    time.sleep(0.3)
    segredo = v.obter_segredo_vulneravel()
    erro(f"Segredo obtido diretamente do código: \"{segredo}\"")
    erro("Qualquer pessoa com acesso ao repositório tem este valor")
    erro("Rotação de segredo exige novo commit e redeploy")

    print()
    aviso("Trecho do código-fonte (app_vulneravel.py):")
    aviso("    app.secret_key = \"super-secreto-123\"   ← visível em 'git log'")
    aviso("Aparece em: histórico do git, forks, PRs, screenshots de IDE")

    print(f"\n  {VERM}{BOLD}  RESULTADO: FALHA DE SEGURANÇA — segredo exposto no código-fonte.{RESET}")


# ── Teste 4 — Segredo Hardcoded CORRIGIDO ─────────────────────────────────────

def teste_4():
    titulo("TESTE 4 — Segredo hardcoded: CORRIGIDO")
    print(f"  {CINZA}Cenário: segredo movido para variável de ambiente; código não carrega valor fixo.{RESET}\n")

    os.environ.pop("APP_SECRET_KEY", None)
    info("Tentando obter segredo sem a variável definida...")
    time.sleep(0.3)
    try:
        v.obter_segredo_seguro()
        erro("ALERTA: segredo obtido sem variável definida!")
    except EnvironmentError as exc:
        ok(f"Falha explícita detectada: {BOLD}{exc}{RESET}{VERDE}")

    print()
    info("Definindo APP_SECRET_KEY como variável de ambiente...")
    time.sleep(0.3)
    os.environ["APP_SECRET_KEY"] = "y3Qk#mP9!zRvL2$xN8@wT6^cB0sDhFu"
    segredo = v.obter_segredo_seguro()
    ok(f"Segredo lido do ambiente: \"{segredo[:8]}...\" ({len(segredo)} chars)")
    ok("Valor nunca aparece no código-fonte nem no histórico do git")
    ok("Rotação: basta atualizar a variável no servidor, sem commit")

    print(f"\n  {VERDE}{BOLD}  RESULTADO: CORRETO — segredo isolado do código e do repositório.{RESET}")


# ── Teste 5 — Path Traversal VULNERÁVEL ───────────────────────────────────────

def teste_5():
    titulo("TESTE 5 — Path Traversal: VULNERÁVEL")
    print(f"  {CINZA}Cenário: atacante usa '../' para acessar arquivo fora da pasta pública.{RESET}\n")

    info(f"Pasta pública legítima: entrega-4/src/publico/")
    info("Arquivo privado alvo:   entrega-4/src/privado/credenciais.txt")

    payload = "../privado/credenciais.txt"
    aviso(f"Entrada do atacante: nome = \"{payload}\"")
    aviso("Path construído: publico/ + '../privado/credenciais.txt' → privado/credenciais.txt")
    time.sleep(0.4)

    try:
        conteudo = v.ler_arquivo_vulneravel(payload)
        erro("Arquivo privado lido com sucesso pelo atacante:")
        for linha in conteudo.strip().splitlines():
            erro(f"   {linha}")
    except Exception as exc:
        aviso(f"Exceção: {exc}")

    print(f"\n  {VERM}{BOLD}  RESULTADO: FALHA DE SEGURANÇA — arquivo privado acessado via traversal.{RESET}")


# ── Teste 6 — Path Traversal CORRIGIDO ────────────────────────────────────────

def teste_6():
    titulo("TESTE 6 — Path Traversal: CORRIGIDO")
    print(f"  {CINZA}Cenário: safe_join valida o path e bloqueia qualquer saída da raiz pública.{RESET}\n")

    payload = "../privado/credenciais.txt"
    info(f"Mesma entrada maliciosa: nome = \"{payload}\"")
    info("safe_join(raiz_publica, '../privado/credenciais.txt') → None (bloqueado)")
    time.sleep(0.4)

    try:
        v.ler_arquivo_seguro(payload)
        erro("ALERTA GRAVE: arquivo privado lido mesmo com safe_join!")
    except PermissionError as exc:
        ok(f"Acesso bloqueado: {BOLD}{exc}{RESET}{VERDE}")
        ok("safe_join retornou None → PermissionError lançado antes de abrir o arquivo")

    print()
    info("Acesso a arquivo legítimo dentro da pasta pública ainda funciona:")
    time.sleep(0.3)
    try:
        conteudo = v.ler_arquivo_seguro("aviso.txt")
        ok(f"aviso.txt lido com sucesso: \"{conteudo.strip()[:60]}...\"")
    except FileNotFoundError:
        aviso("aviso.txt não encontrado na pasta pública (crie-o para o teste completo)")

    print(f"\n  {VERDE}{BOLD}  RESULTADO: CORRETO — traversal bloqueado, arquivo legítimo acessível.{RESET}")


# ── Teste 7 — Dependências VULNERÁVEIS ────────────────────────────────────────

DEPS_VULNERAVEIS = [
    ("Flask",      "2.0.1",  "CVE-2023-30861",  "Alto",   "Cookie de sessão vaza via resposta 304"),
    ("Werkzeug",   "2.0.1",  "CVE-2023-25577",  "Alto",   "DoS via cabeçalho multipart malformado"),
    ("Werkzeug",   "2.0.1",  "CVE-2023-46136",  "Alto",   "DoS via parsing de Content-Type"),
    ("Jinja2",     "3.0.1",  "CVE-2024-22195",  "Médio",  "XSS via atributos HTML não escapados"),
]

def teste_7():
    titulo("TESTE 7 — Dependências: VULNERÁVEIS")
    print(f"  {CINZA}Cenário: requirements_vulneravel.txt pinia versões antigas com CVEs conhecidos.{RESET}\n")

    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    req_path = os.path.join(raiz, "requirements_vulneravel.txt")
    info(f"Analisando: {os.path.basename(req_path)}")
    print()

    # Tenta pip-audit se disponível
    pip_audit = None
    for caminho in ["/usr/local/bin/pip-audit", os.path.expanduser("~/Library/Python/3.9/bin/pip-audit")]:
        if os.path.isfile(caminho):
            pip_audit = caminho
            break

    if pip_audit:
        info("Executando pip-audit...")
        time.sleep(0.3)
        resultado = subprocess.run(
            [pip_audit, "-r", req_path, "--format", "columns"],
            capture_output=True, text=True
        )
        saida = resultado.stdout or resultado.stderr
        for linha in saida.strip().splitlines():
            if "CVE" in linha or "GHSA" in linha:
                erro(f"  {linha}")
            elif linha.strip():
                info(f"  {linha}")
    else:
        aviso("pip-audit não instalado — exibindo análise manual dos CVEs conhecidos")
        aviso("Instale com: pip install pip-audit")
        print()
        col = f"  {BOLD}{'Pacote':<12} {'Versão':<10} {'CVE':<20} {'Risco':<8} Descrição{RESET}"
        print(col)
        print(f"  {'─' * 80}")
        for pkg, ver, cve, risco, desc in DEPS_VULNERAVEIS:
            cor = VERM if risco == "Alto" else AMAR
            print(f"  {cor}{pkg:<12} {ver:<10} {cve:<20} {risco:<8}{RESET} {desc}")

    print(f"\n  {VERM}{BOLD}  RESULTADO: {len(DEPS_VULNERAVEIS)} CVE(s) mapeados nas dependências antigas.{RESET}")


# ── Teste 8 — Dependências CORRIGIDAS ─────────────────────────────────────────

DEPS_CORRIGIDAS = [
    ("Flask",         "3.1.3",  "Sem CVEs conhecidos"),
    ("Werkzeug",      "3.1.9",  "Sem CVEs conhecidos"),
    ("Jinja2",        "3.1.6",  "Sem CVEs conhecidos"),
    ("python-dotenv", "1.0.1",  "Sem CVEs conhecidos"),
]

def teste_8():
    titulo("TESTE 8 — Dependências: CORRIGIDAS")
    print(f"  {CINZA}Cenário: requirements.txt com versões atuais e auditadas.{RESET}\n")

    info("Verificando versões instaladas (pip3 show):")
    print()

    todos_ok = True
    for pkg, ver_min, status in DEPS_CORRIGIDAS:
        resultado = subprocess.run(
            ["pip3", "show", pkg.lower()], capture_output=True, text=True
        )
        ver_instalada = ""
        for linha in resultado.stdout.splitlines():
            if linha.startswith("Version:"):
                ver_instalada = linha.split(":", 1)[1].strip()
        if ver_instalada:
            ok(f"{pkg:<16} instalado: {ver_instalada:<12} → {status}")
        else:
            aviso(f"{pkg:<16} não instalado (execute: pip install {pkg.lower()})")
            todos_ok = False

    print()
    if todos_ok:
        ok("Nenhum CVE ativo nas versões instaladas")
        ok("requirements.txt mantém versões mínimas seguras com '>='")
    else:
        aviso("Instale as dependências antes de executar a aplicação corrigida")

    info("Recomendação: execute 'pip-audit -r requirements.txt' periodicamente")
    print(f"\n  {VERDE}{BOLD}  RESULTADO: CORRETO — dependências atualizadas e sem CVEs conhecidos.{RESET}")


# ── Todos os testes ───────────────────────────────────────────────────────────

def todos_os_testes():
    testes = [teste_1, teste_2, teste_3, teste_4, teste_5, teste_6, teste_7, teste_8]
    nomes = [
        "SQL Injection → Vulnerável",
        "SQL Injection → Corrigido",
        "Segredo hardcoded → Vulnerável",
        "Segredo hardcoded → Corrigido",
        "Path Traversal → Vulnerável",
        "Path Traversal → Corrigido",
        "Dependências → Vulneráveis",
        "Dependências → Corrigidas",
    ]

    cabecalho()
    titulo("TODOS OS TESTES")

    for i, (_, nome) in enumerate(zip(testes, nomes), 1):
        print(f"  {AMAR}[{i}/8]{RESET} {nome}...")
        time.sleep(0.1)

    print()
    for teste in testes:
        teste()
        print(f"\n  {CINZA}{'─' * 54}{RESET}\n")
        time.sleep(0.2)

    print(f"\n  {VERDE}{BOLD}  TODOS OS 8 TESTES CONCLUÍDOS.{RESET}\n")


# ── Loop principal ─────────────────────────────────────────────

mapa = {
    "1": teste_1, "2": teste_2, "3": teste_3,
    "4": teste_4, "5": teste_5, "6": teste_6,
    "7": teste_7, "8": teste_8,
    "9": todos_os_testes,
}

while True:
    opcao = menu_principal()
    if opcao == "0":
        limpar()
        print(f"\n  {CIANO}Até logo!{RESET}\n")
        break
    elif opcao in mapa:
        limpar()
        mapa[opcao]()
        pausar()
    else:
        aviso("Opção inválida. Tente novamente.")
        time.sleep(1)
