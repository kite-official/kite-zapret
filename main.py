"""
Точка входа Slipuzz Zapret из исходников.

Запуск (PowerShell от имени администратора):
    python -m pip install -r launcher-src\requirements.txt
    python main.py

Реальное приложение живёт в `launcher-src/app.py` (`app.main()`),
этот файл — удобный тонкий shim в корне репозитория.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "launcher-src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from app import main  # noqa: E402

if __name__ == "__main__":
    main()
