"""
Aplicação de homologação usada como alvo do laboratório da Entrega 3.

É propositalmente simples: o objetivo da entrega é avaliar a EXPOSIÇÃO de
serviços no ambiente, não a lógica da aplicação. O comportamento inseguro
(modo debug ligado e escuta em 0.0.0.0) é controlado por variáveis de ambiente
para que o script de hardening possa desligá-lo sem alterar o código.

Variáveis:
    APP_HOST   endereço de escuta (inseguro: 0.0.0.0 | corrigido: 127.0.0.1)
    APP_PORT   porta (padrão 5000)
    APP_DEBUG  "1" liga o modo debug do Flask/Werkzeug (NUNCA em produção)
"""
import os

from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/")
def index():
    return (
        "<h1>Portal de Homologação</h1>"
        "<p>Ambiente de testes do Projeto Integrador - Segurança da Informação.</p>"
    )


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(
        host=os.environ.get("APP_HOST", "127.0.0.1"),
        port=int(os.environ.get("APP_PORT", "5000")),
        debug=os.environ.get("APP_DEBUG") == "1",
    )
