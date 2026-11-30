"""
Aplicação Flask PROPOSITALMENTE VULNERÁVEL — Entrega 4.
NÃO USE EM PRODUÇÃO.

Vulnerabilidades intencionais (cada endpoint é um achado):
  [A01] /arquivo  — Path Traversal: nome não é validado
  [A02] secret_key — hardcoded no código-fonte
  [A03] /buscar   — SQL Injection via concatenação
  [A05] debug=True + bind em 0.0.0.0
  [A06] dependências antigas em requirements_vulneravel.txt
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify
from vulnerabilidades import criar_banco_demo, buscar_usuario_vulneravel, ler_arquivo_vulneravel

app = Flask(__name__)
app.secret_key = "super-secreto-123"            # [A02] hardcoded, visível em qualquer clone

_con = sqlite3.connect(":memory:", check_same_thread=False)
criar_banco_demo(_con)


@app.get("/")
def index():
    return "<h1>Portal — VULNERÁVEL</h1><p>Consulte /buscar?nome=admin ou /arquivo?nome=aviso.txt</p>"


@app.get("/buscar")
def buscar():
    """[A03] Tente: /buscar?nome=' OR '1'='1"""
    nome = request.args.get("nome", "")
    return jsonify(buscar_usuario_vulneravel(_con, nome))


@app.get("/arquivo")
def arquivo():
    """[A01] Tente: /arquivo?nome=../privado/credenciais.txt"""
    nome = request.args.get("nome", "")
    try:
        return ler_arquivo_vulneravel(nome), 200, {"Content-Type": "text/plain"}
    except Exception as exc:
        return str(exc), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)  # [A05] debug + bind global
