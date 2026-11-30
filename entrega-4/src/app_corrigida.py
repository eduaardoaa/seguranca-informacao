"""
Aplicação Flask CORRIGIDA — Entrega 4.

Correções aplicadas:
  [A01] safe_join restringe path traversal à pasta pública
  [A02] SECRET_KEY lida de variável de ambiente via python-dotenv
  [A03] Query parametrizada previne SQL Injection
  [A05] debug=False, host=127.0.0.1 via variáveis de ambiente
  [A06] dependências auditadas no requirements.txt
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from flask import Flask, request, jsonify, abort
from vulnerabilidades import criar_banco_demo, buscar_usuario_seguro, ler_arquivo_seguro

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("APP_SECRET_KEY") or (_ for _ in ()).throw(  # type: ignore
    RuntimeError("APP_SECRET_KEY não definida. Veja .env.example.")
)

_con = sqlite3.connect(":memory:", check_same_thread=False)
criar_banco_demo(_con)


@app.get("/")
def index():
    return "<h1>Portal — CORRIGIDA</h1><p>Consulte /buscar?nome=admin ou /arquivo?nome=aviso.txt</p>"


@app.get("/buscar")
def buscar():
    """[A03] Query parametrizada — injeção SQL impossível."""
    nome = request.args.get("nome", "")
    return jsonify(buscar_usuario_seguro(_con, nome))


@app.get("/arquivo")
def arquivo():
    """[A01] safe_join — path traversal bloqueado."""
    nome = request.args.get("nome", "")
    try:
        return ler_arquivo_seguro(nome), 200, {"Content-Type": "text/plain"}
    except PermissionError:
        abort(403)
    except FileNotFoundError:
        abort(404)


if __name__ == "__main__":
    _debug = os.environ.get("APP_DEBUG", "0") == "1"
    app.run(
        host=os.environ.get("APP_HOST", "127.0.0.1"),
        port=int(os.environ.get("APP_PORT", "5002")),
        debug=_debug,
    )
