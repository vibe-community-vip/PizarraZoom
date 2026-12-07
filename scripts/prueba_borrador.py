# -*- coding: utf-8 -*-
"""Prueba del borrador (B y Shift+B) sin abrir nada en pantalla (la ventana nunca se muestra).

Uso:  python scripts/prueba_borrador.py
Manda eventos de mouse y teclado a la pizarra en modo invisible, comprueba que
borre lo que debe y que Ctrl+Z lo devuelva, y guarda docs/borrador.png con el
antes y el después.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QKeyEvent, QMouseEvent, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pizarra.config import PALETTE, load_config  # noqa: E402
from pizarra.drawing import Item  # noqa: E402
from pizarra.overlay import Overlay  # noqa: E402

W, H = 580, 540
NONE = Qt.KeyboardModifier.NoModifier


def key(ov, k, mods=NONE, text=""):
    ov.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, k, mods, text))


def mouse(ov, typ, x, y, mods=NONE):
    btn = Qt.MouseButton.LeftButton
    btns = Qt.MouseButton.NoButton if typ == QEvent.Type.MouseButtonRelease else btn
    ev = QMouseEvent(typ, QPointF(x, y), QPointF(x, y), btn, btns, mods)
    {QEvent.Type.MouseButtonPress: ov.mousePressEvent,
     QEvent.Type.MouseMove: ov.mouseMoveEvent,
     QEvent.Type.MouseButtonRelease: ov.mouseReleaseEvent}[typ](ev)


def drag(ov, pts, mods=NONE):
    mouse(ov, QEvent.Type.MouseButtonPress, *pts[0], mods)
    for p in pts[1:]:
        mouse(ov, QEvent.Type.MouseMove, *p, mods)
    mouse(ov, QEvent.Type.MouseButtonRelease, *pts[-1], mods)


def line_pts(a, b, n=30):
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def fresh(cfg):
    ov = Overlay(cfg)
    ov.setGeometry(0, 0, W, H)
    ov.mode = "draw"
    ov.board = "dark"
    ov.items, ov.history = [], []
    ov._layer = ov._bg_cache = None
    # Lo mismo en las dos mitades: trazo libre, rectángulo, flecha.
    drag(ov, [(80 + i * 4, 170 + 40 * ((i % 20) / 10 - 1) ** 2 * (1 if i % 40 < 20 else -1)) for i in range(100)])
    key(ov, Qt.Key.Key_A, text="a")                      # azul
    drag(ov, [(110, 260), (420, 400)], Qt.KeyboardModifier.ControlModifier)
    key(ov, Qt.Key.Key_O, text="o")                      # ámbar
    drag(ov, [(110, 470), (480, 470)], Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    key(ov, Qt.Key.Key_R, text="r")
    return ov


def label(pm, text, x):
    p = QPainter(pm)
    p.setPen(QColor("#F5F5F7"))
    f = QFont("Segoe UI Variable Display", 15)
    f.setWeight(QFont.Weight.DemiBold)
    p.setFont(f)
    p.drawText(x, 60, text)
    p.end()


def main() -> int:
    app = QApplication(sys.argv)  # noqa: F841
    cfg = load_config()
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("OK   " if cond else "FALLA") + " " + msg)
        ok &= bool(cond)

    # ---- B: borra la línea completa con solo tocarla ----
    ov = fresh(cfg)
    before = ov.grab()
    n0 = len(ov.items)
    check(n0 == 3, f"se dibujaron 3 trazos ({n0})")
    check(PALETTE["A"][0] == "azul" and "B" not in PALETTE, "A es azul y B ya no es un color")
    key(ov, Qt.Key.Key_B, text="b")
    check(ov.eraser == "stroke", "B activa el borrador de línea completa")
    drag(ov, line_pts((420, 250), (420, 520)))           # toca el rectángulo y la flecha por la orilla
    check(len(ov.items) == 1 and ov.items[0].kind == "pen", "B borró el rectángulo y la flecha completos")
    stroke_after = ov.grab()
    stroke_cursor = ov.cursor().pixmap()
    key(ov, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    check(len(ov.items) == 3, "Ctrl+Z devuelve toda la pasada del borrador de una vez")

    # ---- Shift+B: goma, borra solo el pedazo por donde pasa ----
    ov = fresh(cfg)
    key(ov, Qt.Key.Key_B, Qt.KeyboardModifier.ShiftModifier, "B")
    check(ov.eraser == "segment", "Shift+B activa la goma")
    drag(ov, line_pts((260, 90), (260, 520)))            # corta los tres por la mitad
    kinds = sorted(it.kind for it in ov.items)
    check(len(ov.items) >= 6, f"la goma partió los trazos en pedazos ({len(ov.items)}: {kinds})")
    check("poly" in kinds, "la punta de la flecha se conserva al cortar la flecha por el medio")
    seg_after = ov.grab()
    seg_cursor = ov.cursor().pixmap()
    key(ov, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    check(len(ov.items) == 3 and {it.kind for it in ov.items} == {"pen", "rect", "arrow"},
          "Ctrl+Z devuelve las figuras originales enteras")

    # ---- Cambiar de borrador y salir ----
    key(ov, Qt.Key.Key_B, Qt.KeyboardModifier.ShiftModifier, "B")
    key(ov, Qt.Key.Key_B, text="b")
    check(ov.eraser == "stroke", "B cambia de goma a línea completa")
    key(ov, Qt.Key.Key_B, text="b")
    check(ov.eraser is None, "B otra vez apaga el borrador")
    key(ov, Qt.Key.Key_B, text="b")
    key(ov, Qt.Key.Key_G, text="g")
    check(ov.eraser is None and ov.color_key == "G", "elegir un color vuelve a la pluma")
    key(ov, Qt.Key.Key_B, text="b")
    r0 = ov.eraser_radius
    key(ov, Qt.Key.Key_Up)
    check(ov.eraser_radius > r0, "la flecha arriba agranda el borrador")
    cur = ov.cursor().pixmap()
    check(not cur.isNull() and cur.width() >= 2 * ov.eraser_radius, "el cursor muestra el tamaño del borrador")

    # ---- E también se deshace ----
    ov = fresh(cfg)
    key(ov, Qt.Key.Key_E, text="e")
    check(not ov.items, "E borra todo")
    key(ov, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    check(len(ov.items) == 3, "Ctrl+Z recupera lo borrado con E")

    # ---- Imagen: antes · B · Shift+B ----
    sheet = QPixmap(W * 3 + 20, H + 10)
    sheet.fill(QColor("#14151A"))
    p = QPainter(sheet)
    for i, pm in enumerate((before, stroke_after, seg_after)):
        p.drawPixmap(i * (W + 5) + 5, 5, pm)
    # El cursor de cada borrador, dibujado donde terminó la pasada.
    for i, (cur, x) in enumerate(((stroke_cursor, 420), (seg_cursor, 260)), start=1):
        p.drawPixmap(round(i * (W + 5) + 5 + x - cur.width() / cur.devicePixelRatio() / 2),
                     round(5 + 520 - cur.height() / cur.devicePixelRatio() / 2), cur)
    p.end()
    for i, t in enumerate(("Antes", "B: línea completa (pasé por x=420)", "Shift+B: goma (pasé por x=260)")):
        label(sheet, t, i * (W + 5) + 30)
    (ROOT / "docs").mkdir(exist_ok=True)
    sheet.save(str(ROOT / "docs" / "borrador.png"))
    print("imagen: docs/borrador.png")
    print("TODO BIEN" if ok else "HAY FALLAS")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
