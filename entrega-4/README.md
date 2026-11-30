# Entrega 4 — Auditoria e correção de vulnerabilidades

**Disciplina:** Segurança da Informação — Unit  
**Equipe:** Eduardo Andrade Almeida, Gabriel Lima de Carvalho e Hyago Oliveira Costa  
**Docente:** Ana Carla do Nascimento Santos

## Problema e objetivo

Uma aplicação Flask de homologação (introduzida na Entrega 3) será publicada e,
antes disso, precisa passar por revisão de segurança. O objetivo é auditar o
código e as dependências, identificar vulnerabilidades, mapeá-las a referências
reconhecidas (OWASP Top 10 2021, ASVS e ISO/IEC 27002:2022) e corrigir ao menos
dois achados verificáveis com reteste documentado.

## Execução

Requisito: Python 3.10 ou superior, Flask e Werkzeug instalados.

```sh
pip install -r entrega-4/requirements.txt
```

Execute o menu interativo na raiz do repositório:

```sh
python3 entrega-4/src/menu.py
```

Execute os testes automatizados (gera evidência em `entrega-4/evidencias/`):

```sh
python3 -X utf8 entrega-4/tests/executar.py
```

Para usar a aplicação corrigida, copie `.env.example` para `.env` e preencha:

```sh
cp entrega-4/.env.example entrega-4/.env
# edite .env e defina APP_SECRET_KEY com um valor aleatório
python3 entrega-4/src/app_corrigida.py
```

| Opção | Operação |
| --- | --- |
| 1 | SQL Injection na versão **vulnerável** (payload extrai todos os registros) |
| 2 | SQL Injection na versão **corrigida** (mesmo payload retorna lista vazia) |
| 3 | Segredo hardcoded na versão **vulnerável** (SECRET_KEY visível no código) |
| 4 | Segredo hardcoded na versão **corrigida** (lido de variável de ambiente) |
| 5 | Path Traversal na versão **vulnerável** (lê arquivo fora da raiz pública) |
| 6 | Path Traversal na versão **corrigida** (safe_join bloqueia o acesso) |
| 7 | Dependências **vulneráveis** (requirements_vulneravel.txt com 4 CVEs) |
| 8 | Dependências **corrigidas** (requirements.txt auditado e limpo) |
| 9 | Executar os 8 cenários em sequência |
| 0 | Sair |

## Vulnerabilidades auditadas

| # | Achado | OWASP Top 10 (2021) | ASVS | ISO/IEC 27002:2022 | Risco |
| - | ------ | ------------------- | ---- | ------------------ | ----- |
| 1 | SQL Injection via concatenação de string | A03 — Injection | V5.3.4 | 8.28 — Secure coding | Crítico |
| 2 | SECRET_KEY hardcoded no código-fonte | A02 — Cryptographic Failures | V2.10.1 | 8.12 — Information classification | Alto |
| 3 | Path Traversal no endpoint de arquivo | A01 — Broken Access Control | V12.3.1 | 8.3 — Information assets | Alto |
| 4 | debug=True e bind em 0.0.0.0 | A05 — Security Misconfiguration | V14.1.1 | 8.9 — Configuration management | Médio |
| 5 | Dependências com CVEs conhecidos | A06 — Vulnerable Components | V1.14.1 | 8.8 — Management of vuln | Alto |

## Matriz achado / risco / referência / correção / reteste

| # | Achado | Risco | Referência | Correção aplicada | Reteste |
| - | ------ | ----- | ---------- | ----------------- | ------- |
| 1 | SQL Injection | Crítico | OWASP A03, ASVS V5.3.4, ISO 8.28 | Query parametrizada com placeholder `?` | ✔ Teste 2 + `test_injecao_segura_retorna_vazio` |
| 2 | SECRET_KEY hardcoded | Alto | OWASP A02, ASVS V2.10.1, ISO 8.12 | `python-dotenv` + `.env` ignorado pelo git | ✔ Teste 4 + `test_segredo_seguro_le_do_ambiente` |
| 3 | Path Traversal | Alto | OWASP A01, ASVS V12.3.1, ISO 8.3 | `werkzeug.security.safe_join` valida o caminho | ✔ Teste 6 + `test_seguro_bloqueia_traversal` |
| 4 | debug=True + 0.0.0.0 | Médio | OWASP A05, ASVS V14.1.1, ISO 8.9 | `APP_HOST` e `APP_DEBUG` via variáveis de ambiente | ✔ App corrigida lê env vars |
| 5 | Dependências antigas | Alto | OWASP A06, ASVS V1.14.1, ISO 8.8 | Versões mínimas seguras em `requirements.txt` | ✔ Teste 8 + verificação de versões |

## Algoritmo/abordagem e justificativa

### SQL Injection (A03)

A versão vulnerável monta a query com f-string: `f"... WHERE nome = '{entrada}'"`.
Qualquer `'` na entrada quebra a sintaxe SQL e permite injeção arbitrária.

A correção usa o placeholder `?` do driver SQLite: `cursor.execute("... WHERE nome = ?", (entrada,))`.
O driver serializa o valor como dado, nunca como SQL — a injeção se torna
estruturalmente impossível, independentemente do conteúdo da entrada.

### Segredo hardcoded (A02)

Constante `app.secret_key = "super-secreto-123"` no código é visível em qualquer
clone do repositório, em capturas de tela de IDE e no histórico do git.
Rotacionar exige novo commit e redeploy, e a versão comprometida persiste no histórico.

A correção usa `python-dotenv` para carregar um arquivo `.env` local (listado
no `.gitignore`) e lê o valor via `os.environ.get("APP_SECRET_KEY")`. O código
falha explicitamente na inicialização se a variável não estiver definida, evitando
que a aplicação suba com um segredo ausente ou padrão.

### Path Traversal (A01)

A versão vulnerável constrói o caminho com `RAIZ_PUBLICA / nome`, onde `nome`
pode ser `../privado/credenciais.txt`. O Python resolve o `../` e abre o arquivo
fora da pasta pública sem reclamar.

A correção usa `werkzeug.security.safe_join(raiz, nome)`, que retorna `None`
quando o caminho resultante sai da raiz. A função lança `PermissionError` antes
de tentar abrir qualquer arquivo, independentemente do sistema operacional.

### Debug mode e bind (A05)

`debug=True` ativa o console Werkzeug acessível pelo navegador, que permite
execução de código arbitrário. `host="0.0.0.0"` expõe a porta em todas as
interfaces, incluindo as externas.

A correção lê `APP_DEBUG` e `APP_HOST` de variáveis de ambiente, com padrões
seguros (`0` e `127.0.0.1`). Em produção, o debug permanece desligado sem
qualquer alteração de código.

### Dependências vulneráveis (A06)

O `requirements_vulneravel.txt` pinia Flask 2.0.1 e Werkzeug 2.0.1, que
acumularam CVEs entre 2023 e 2024 (DoS, vazamento de cookie). O `requirements.txt`
define versões mínimas sem CVEs ativos. A auditoria deve ser repetida
periodicamente com `pip-audit -r requirements.txt`.

## Estrutura do projeto

```text
entrega-4/
├── src/
│   ├── vulnerabilidades.py    # Lógica compartilhada: versão vulnerável e corrigida
│   ├── app_vulneravel.py      # Flask com as 5 vulnerabilidades intencionais
│   ├── app_corrigida.py       # Flask com todas as correções aplicadas
│   ├── menu.py                # Menu interativo colorido
│   ├── publico/               # Pasta pública (acessível)
│   │   └── aviso.txt
│   └── privado/               # Pasta privada (nunca deve ser acessível via web)
│       └── credenciais.txt    # Credenciais FICTÍCIAS para demonstração
├── tests/
│   ├── test_correcoes.py      # 18 testes automatizados
│   └── executar.py            # Runner com saída colorida e evidência
├── evidencias/
│   ├── 1_auditoria_e_demonstracoes.txt
│   └── 2_testes_automatizados.txt
├── .env.example               # Template de variáveis de ambiente
├── requirements_vulneravel.txt  # Versões antigas com CVEs (apenas para demo)
└── requirements.txt           # Versões corrigidas e auditadas
```

## Testes e evidências

Os 18 testes cobrem:

- Injeção SQL: consulta legítima, payload `' OR '1'='1`, payload `DROP TABLE`, banco de 3 registros
- Gestão de segredos: constante hardcoded, variável ausente, variável vazia, leitura correta
- Path traversal: arquivo público, `../privado/`, path absoluto, variações de traversal, arquivo inexistente

Todos os testes usam dados fictícios em memória. O runner salva saída sem
códigos ANSI em `evidencias/2_testes_automatizados.txt`.

```sh
python3 -X utf8 entrega-4/tests/executar.py
```

- [Auditoria e demonstrações](evidencias/1_auditoria_e_demonstracoes.txt)
- [Resultado dos 18 testes automatizados](evidencias/2_testes_automatizados.txt)

## Riscos, limitações e melhorias

Escopo didático. Não há autenticação, autorização por rota, proteção CSRF,
rate limiting, TLS ou registro de auditoria (logs de acesso). Implementar ao
menos os três primeiros antes de qualquer exposição pública.

O `.env` protege segredos em desenvolvimento; em produção, usar cofre dedicado
(HashiCorp Vault, AWS Secrets Manager, variáveis de CI/CD protegidas) para
eliminar o arquivo de disco.

A auditoria de dependências com `pip-audit` deve ser automatizada em CI/CD e
repetida a cada semana. A lista de CVEs cresce; uma versão sem CVE hoje pode
receber um amanhã.

O `safe_join` do Werkzeug protege contra traversal de caminho, mas não valida
o tipo nem o tamanho do arquivo lido. Em produção, adicionar validação de
extensão permitida e limite de tamanho.

As vulnerabilidades de SQL Injection, hardcoded secret e path traversal são
**verificáveis e corrigidas**. O achado de debug mode e o de dependências são
demonstrados na aplicação e no requirements, mas não têm testes de integração
com servidor em execução (escopo didático local).

## Referências

- [OWASP Top 10 2021](https://owasp.org/www-project-top-ten/)
- [OWASP ASVS 4.0](https://owasp.org/www-project-application-security-verification-standard/)
- [OWASP — SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [OWASP — Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [OWASP — Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html)
- [NIST CSF 2.0](https://www.nist.gov/cyberframework)
- [Python — sqlite3 (parameterized queries)](https://docs.python.org/3/library/sqlite3.html)
- [Werkzeug — werkzeug.security.safe_join](https://werkzeug.palletsprojects.com/en/latest/utils/#werkzeug.security.safe_join)
- [python-dotenv](https://pypi.org/project/python-dotenv/)
- [pip-audit — PyPA](https://pypi.org/project/pip-audit/)
- [CVE-2023-30861 — Flask](https://nvd.nist.gov/vuln/detail/CVE-2023-30861)
- [CVE-2023-25577 — Werkzeug](https://nvd.nist.gov/vuln/detail/CVE-2023-25577)
- [CVE-2024-22195 — Jinja2](https://nvd.nist.gov/vuln/detail/CVE-2024-22195)
