"""Runs an expression with one of the .js files of the widgets and prints the answer, as JSON.

Usage: rodar_js.py FILE.js EXPRESSION
"""

import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtQml import QJSEngine

app = QCoreApplication(sys.argv[:1])
motor = QJSEngine()
codigo = Path(sys.argv[1]).read_text(encoding="utf-8").replace(".pragma library", "")
resposta = motor.evaluate(f"{codigo}\nJSON.stringify({sys.argv[2]})")
if resposta.isError():
    sys.exit(resposta.toString())
print(resposta.toString())
