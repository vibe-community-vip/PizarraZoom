# -*- coding: utf-8 -*-
"""Punto de entrada: `python pizarra_zoom.py` (o `pythonw` para correr sin consola)."""
import faulthandler
import sys
import time
from pathlib import Path

LOG = Path(__file__).resolve().parent / "logs" / "pizarra.log"


def _log_sin_consola() -> None:
    """Con pythonw no hay consola: errores, avisos de Qt y cierres inesperados
    van a logs/pizarra.log para poder ver qué pasó."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    LOG.parent.mkdir(exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        LOG.replace(LOG.with_suffix(".log.1"))
    f = open(LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = f
    print(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} arranca Pizarra Zoom =====")
    # Si el proceso se cae (p. ej. 0xC0000005), deja la pila de Python de cada hilo.
    faulthandler.enable(file=f, all_threads=True)

    from PySide6.QtCore import qInstallMessageHandler

    def qt_msg(mode, ctx, msg):
        print(f"[qt {time.strftime('%H:%M:%S')}] {msg}")

    qInstallMessageHandler(qt_msg)


if __name__ == "__main__":
    _log_sin_consola()
    from pizarra.app import main

    raise SystemExit(main())
