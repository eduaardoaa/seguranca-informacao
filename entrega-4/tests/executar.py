"""
Executor de testes com saída colorida e registro de evidência.
Execute: python3 -X utf8 entrega-4/tests/executar.py
"""

import io
import os
import re
import sys
import time
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))

RESET = "\033[0m"; BOLD = "\033[1m"; VERDE = "\033[92m"
VERM  = "\033[91m"; AZUL = "\033[94m"; CINZA = "\033[90m"
AMAR  = "\033[93m"; BRANCO = "\033[97m"


def strip_ansi(texto: str) -> str:
    return re.sub(r"\033\[[0-9;]*m", "", texto)


class ResultadoColorido(unittest.TextTestResult):
    def __init__(self, stream, descriptions, verbosity):
        super().__init__(stream, descriptions, verbosity)
        self._inicio = {}

    def startTest(self, test):
        super().startTest(test)
        self._inicio[test] = time.time()
        nome = test.shortDescription() or str(test)
        self.stream.write(f"  {CINZA}→{RESET}  {nome[:65]:<65} ")
        self.stream.flush()

    def addSuccess(self, test):
        super().addSuccess(test)
        dur = time.time() - self._inicio.get(test, time.time())
        self.stream.write(f"{VERDE}{BOLD}PASSOU{RESET}  {CINZA}{dur:.2f}s{RESET}\n")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        dur = time.time() - self._inicio.get(test, time.time())
        self.stream.write(f"{VERM}{BOLD}FALHOU{RESET}  {CINZA}{dur:.2f}s{RESET}\n")

    def addError(self, test, err):
        super().addError(test, err)
        dur = time.time() - self._inicio.get(test, time.time())
        self.stream.write(f"{AMAR}{BOLD}ERRO  {RESET}  {CINZA}{dur:.2f}s{RESET}\n")

    def printErrors(self):
        for kind, casos in [("FALHA", self.failures), ("ERRO", self.errors)]:
            for test, trace in casos:
                print(f"\n{VERM}{BOLD}── {kind}: {test} ──{RESET}")
                print(f"{CINZA}{trace.strip()}{RESET}")


def main():
    captura = io.StringIO()
    stream_dual = type("Dual", (), {
        "write":  lambda s, t: (sys.stdout.write(t), captura.write(strip_ansi(t))),
        "flush":  lambda s:    (sys.stdout.flush(),  captura.flush()),
        "writeln": lambda s, t="": (sys.stdout.write(t + "\n"), captura.write(t + "\n")),
    })()

    print(f"\n{BOLD}{BRANCO}  ╔══════════════════════════════════════════════════════╗")
    print(f"  ║   ENTREGA 4 — Testes Automatizados                 ║")
    print(f"  ╚══════════════════════════════════════════════════════╝{RESET}\n")

    inicio = time.time()
    loader = unittest.TestLoader()
    suite  = loader.discover(os.path.dirname(os.path.abspath(__file__)), pattern="test_*.py")

    runner = unittest.TextTestRunner(
        stream=stream_dual,
        resultclass=ResultadoColorido,
        verbosity=2,
    )

    print(f"  {AZUL}{BOLD}{'─' * 54}{RESET}")
    resultado = runner.run(suite)
    duracao = time.time() - inicio

    passou = resultado.testsRun - len(resultado.failures) - len(resultado.errors)
    cor    = VERDE if resultado.wasSuccessful() else VERM

    print(f"\n  {AZUL}{BOLD}{'─' * 54}{RESET}")
    print(f"  {BOLD}Resultado:{RESET}  {cor}{BOLD}{passou}/{resultado.testsRun} testes passaram{RESET}"
          f"  {CINZA}({duracao:.2f}s total){RESET}\n")

    # Salva evidência sem códigos ANSI
    ev_dir  = os.path.join(RAIZ, "evidencias")
    os.makedirs(ev_dir, exist_ok=True)
    ev_path = os.path.join(ev_dir, "2_testes_automatizados.txt")
    with open(ev_path, "w", encoding="utf-8") as f:
        f.write(captura.getvalue())
    print(f"  {CINZA}Evidência salva em: {os.path.relpath(ev_path)}{RESET}\n")

    sys.exit(0 if resultado.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
