# -*- coding: utf-8 -*-
"""Fuzz sin ventanas: repite al azar lo que se hace desde un controlador
(Puente F1) o el teclado: K/W, B/Shift+B, X, colores y Shift+color, Ctrl+Z/Y,
rueda del mouse en ráfagas, trazos, texto, abrir y cerrar con animación.

    .\\venv\\Scripts\\python.exe scripts\\fuzz_overlay.py [segundos] [semilla]

Cualquier excepción de Python se cuenta como falla; si algo tumba el proceso,
faulthandler imprime dónde. Termina en TODO BIEN.
"""
from __future__ import annotations

import faulthandler
import random
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
faulthandler.enable()

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPixmap, QWheelEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pizarra.config import PALETTE, load_config  # noqa: E402
from pizarra.overlay import Overlay  # noqa: E402

W, H = 1200, 700
NONE = Qt.KeyboardModifier.NoModifier
CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier


def key(ov, k, mods=NONE, text=""):
    ov.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, k, mods, text))


def mouse(ov, typ, x, y, mods=NONE):
    btn = Qt.MouseButton.LeftButton
    btns = Qt.MouseButton.NoButton if typ == QEvent.Type.MouseButtonRelease else btn
    ev = QMouseEvent(typ, QPointF(x, y), QPointF(x, y), btn, btns, mods)
    {QEvent.Type.MouseButtonPress: ov.mousePressEvent,
     QEvent.Type.MouseMove: ov.mouseMoveEvent,
     QEvent.Type.MouseButtonRelease: ov.mouseReleaseEvent}[typ](ev)


def wheel(ov, steps):
    ev = QWheelEvent(QPointF(300, 300), QPointF(300, 300), QPoint(0, 0), QPoint(0, 120 * steps),
                     Qt.MouseButton.NoButton, NONE, Qt.ScrollPhase.NoScrollPhase, False)
    ov.wheelEvent(ev)


def fake_shot() -> QPixmap:
    pm = QPixmap(W, H)
    pm.fill(QColor("#20242c"))
    p = QPainter(pm)
    p.setPen(QColor("#dddddd"))
    for y in range(20, H, 24):
        p.drawText(20, y, "dato de prueba 1234 correo@ejemplo.com " * 3)
    p.end()
    return pm


def setup(ov, rng, shot):
    """Lo que hace open() pero sin mostrar la ventana."""
    ov.shot = shot
    ov.mode = rng.choice(["zoom", "draw"])
    ov.items.clear()
    ov.current = ov.text_item = ov.board = None
    ov.closing = False
    ov._close_composite = None
    ov.anchor = QPointF(rng.uniform(0, W), rng.uniform(0, H))
    ov.tab_down = False
    ov.eraser = None
    ov.blur_mode = False
    ov._blur_src = None
    ov.history, ov.future = [], []
    ov._layer = ov._bg_cache = None
    ov.zoom = ov.zoom_target = 2.0 if ov.mode == "zoom" else 1.0


def main() -> int:
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 30
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else int(time.time())
    rng = random.Random(seed)
    app = QApplication(sys.argv)
    cfg = load_config()
    ov = Overlay(cfg)
    ov.setGeometry(0, 0, W, H)
    shot = fake_shot()
    setup(ov, rng, shot)
    colors = [getattr(Qt.Key, f"Key_{c}") for c in PALETTE]
    letters = {k: getattr(Qt.Key, f"Key_{k}") for k in "KWBXTEZYCS"}
    errors: dict[str, int] = {}
    n = 0

    def act():
        r = rng.random()
        if r < 0.10:
            key(ov, rng.choice(colors), SHIFT if rng.random() < 0.4 else NONE)
        elif r < 0.18:
            key(ov, letters[rng.choice("KW")])
        elif r < 0.24:
            key(ov, letters["B"], SHIFT if rng.random() < 0.5 else NONE)
        elif r < 0.30:
            key(ov, letters["X"])
        elif r < 0.38:
            key(ov, letters[rng.choice("ZY")], CTRL | (SHIFT if rng.random() < 0.3 else NONE))
        elif r < 0.40:
            key(ov, letters["E"])
        elif r < 0.50:
            for _ in range(rng.randint(1, 8)):  # ráfaga de rueda sintética
                wheel(ov, rng.choice([-1, 1]))
                if rng.random() < 0.5:
                    ov._anim_tick() if ov._anim_timer.isActive() else None
        elif r < 0.53:
            key(ov, letters["T"], text="t")
            for ch in "hola":
                key(ov, getattr(Qt.Key, f"Key_{ch.upper()}"), text=ch)
            if rng.random() < 0.5:
                ov.escape()
        elif r < 0.56:
            key(ov, rng.choice([Qt.Key.Key_Up, Qt.Key.Key_Down]))
        elif r < 0.60:
            ov.event(QKeyEvent(QEvent.Type.KeyPress if rng.random() < 0.5 else QEvent.Type.KeyRelease,
                               Qt.Key.Key_Tab, NONE))
        elif r < 0.62:
            key(ov, Qt.Key.Key_Alt)
        elif r < 0.85:
            mods = rng.choice([NONE, NONE, CTRL, SHIFT, CTRL | SHIFT])
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            mouse(ov, QEvent.Type.MouseButtonPress, x, y, mods)
            for _ in range(rng.randint(1, 25)):
                x += rng.uniform(-40, 40)
                y += rng.uniform(-40, 40)
                mouse(ov, QEvent.Type.MouseMove, x, y, mods)
                if rng.random() < 0.05:
                    key(ov, Qt.Key.Key_Alt)
                if rng.random() < 0.1:
                    ov.grab()
            mouse(ov, QEvent.Type.MouseButtonRelease, x, y, mods)
        elif r < 0.90:
            ov.request_close() if ov.isVisible() else None
            # cierre con animación: tics hasta terminar, a veces interrumpidos
            ov.closing = rng.random() < 0.5
            if ov.closing:
                ov._close_composite = ov.grab()
                ov._close_from = max(ov.zoom, 1.5)
                ov._start_anim(ov._close_from, 1.0, 50)
                for _ in range(rng.randint(1, 6)):
                    ov._anim_tick()
                    ov.grab()
                ov._finish_close()
            setup(ov, rng, shot)
        else:
            ov.grab()

    t0 = time.monotonic()
    while time.monotonic() - t0 < secs:
        try:
            act()
            if rng.random() < 0.3:
                ov.grab()
            app.processEvents()
        except Exception:
            tb = traceback.format_exc()
            sig = tb.strip().splitlines()[-1] + " @ " + [l for l in tb.splitlines() if "pizarra" in l][-1].strip()
            if sig not in errors:
                print("EXCEPCIÓN:\n" + tb)
            errors[sig] = errors.get(sig, 0) + 1
            setup(ov, rng, shot)
        n += 1
    print(f"{n} acciones en {secs:.0f} s (semilla {seed}), {len(ov.items)} trazos al final")
    for sig, c in errors.items():
        print(f"  x{c}  {sig}")
    print("TODO BIEN" if not errors else f"FALLARON {len(errors)} tipos de error")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
