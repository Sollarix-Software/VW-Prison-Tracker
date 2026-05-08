"""
Настройка логирования агента.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

try:
    import colorlog
    _HAS_COLORLOG = True
except ImportError:
    _HAS_COLORLOG = False


def setup_logging(level: str = "INFO", log_file: str | None = "agent.log"):
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    fmt = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
    datefmt = "%H:%M:%S"

    # Консольный хэндлер
    if _HAS_COLORLOG:
        color_fmt = (
            "%(log_color)s%(asctime)s%(reset)s "
            "[%(log_color)s%(levelname)-8s%(reset)s] "
            "%(name)s: %(message)s"
        )
        console_handler = colorlog.StreamHandler(sys.stdout)
        console_handler.setFormatter(colorlog.ColoredFormatter(
            color_fmt,
            datefmt=datefmt,
            log_colors={
                "DEBUG":    "cyan",
                "INFO":     "green",
                "WARNING":  "yellow",
                "ERROR":    "red",
                "CRITICAL": "bold_red",
            },
        ))
    else:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))

    root.addHandler(console_handler)

    # Файловый хэндлер
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))
        root.addHandler(file_handler)
