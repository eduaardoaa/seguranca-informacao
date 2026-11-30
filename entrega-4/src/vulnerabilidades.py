"""
Implementações vulnerável e segura dos três controles auditados.
Importado pelo menu e pelos testes; não sobe nenhum servidor HTTP.
"""
import os
import sqlite3
from pathlib import Path

from werkzeug.security import safe_join

RAIZ_PUBLICA = Path(__file__).parent / "publico"
RAIZ_PRIVADA = Path(__file__).parent / "privado"

# ─── A03 — Injeção SQL ────────────────────────────────────────────────────────

def criar_banco_demo(con: sqlite3.Connection) -> None:
    con.execute(
        "CREATE TABLE IF NOT EXISTS usuarios "
        "(id INTEGER PRIMARY KEY, nome TEXT, perfil TEXT)"
    )
    con.executemany(
        "INSERT OR IGNORE INTO usuarios VALUES (?, ?, ?)",
        [
            (1, "admin",   "administrador"),
            (2, "alice",   "operador"),
            (3, "bob",     "leitura"),
        ],
    )
    con.commit()


def buscar_usuario_vulneravel(con: sqlite3.Connection, entrada: str) -> list:
    """A03 — concatenação direta: permite injeção de SQL."""
    return con.execute(
        f"SELECT id, nome, perfil FROM usuarios WHERE nome = '{entrada}'"
    ).fetchall()


def buscar_usuario_seguro(con: sqlite3.Connection, entrada: str) -> list:
    """A03 — placeholder '?': driver escapa o valor, injeção impossível."""
    return con.execute(
        "SELECT id, nome, perfil FROM usuarios WHERE nome = ?", (entrada,)
    ).fetchall()


# ─── A02 — Segredo hardcoded ──────────────────────────────────────────────────

SEGREDO_HARDCODED = "super-secreto-123"


def obter_segredo_vulneravel() -> str:
    """A02 — retorna a constante embutida no código-fonte."""
    return SEGREDO_HARDCODED


def obter_segredo_seguro() -> str:
    """A02 — lê de variável de ambiente; falha explícita se ausente."""
    valor = os.environ.get("APP_SECRET_KEY", "").strip()
    if not valor:
        raise EnvironmentError(
            "APP_SECRET_KEY não definida. Copie .env.example → .env e preencha."
        )
    return valor


# ─── A01 — Path Traversal ────────────────────────────────────────────────────

def ler_arquivo_vulneravel(nome: str) -> str:
    """A01 — constrói path sem validar: '../privado/x' sai da raiz pública."""
    caminho = RAIZ_PUBLICA / nome
    return caminho.read_text(encoding="utf-8", errors="replace")


def ler_arquivo_seguro(nome: str) -> str:
    """A01 — safe_join bloqueia qualquer traversal fora da raiz pública."""
    caminho = safe_join(str(RAIZ_PUBLICA), nome)
    if caminho is None:
        raise PermissionError(
            f"Acesso negado: '{nome}' aponta fora de '{RAIZ_PUBLICA.name}/'."
        )
    p = Path(caminho)
    if not p.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {nome}")
    return p.read_text(encoding="utf-8", errors="replace")
