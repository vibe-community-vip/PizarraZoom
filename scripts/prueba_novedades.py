# -*- coding: utf-8 -*-
"""Prueba de rehacer, flecha curva con Alt, texto que sigue al mouse y grosor recordado.

Uso:  python scripts/prueba_novedades.py
No muestra ventanas (la pizarra nunca se abre en pantalla). Termina en TODO BIEN y
guarda docs/flecha-curva.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from PySide6.QtCore import QEvent, QPointF, QSettings, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)

from prueba_borrador import drag, key, line_pts, mouse  # noqa: E402
from pizarra import eraser  # noqa: E402
from pizarra.config import load_config  # noqa: E402
from pizarra.overlay import Overlay  # noqa: E402

CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
MOVE, PRESS, RELEASE = QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease
fallas: list[str] = []


def check(ok: bool, que: str) -> None:
    print(("ok   " if ok else "FALLA"), que)
    if not ok:
        fallas.append(que)


def fresh(cfg) -> Overlay:
    ov = Overlay(cfg)
    ov.setGeometry(0, 0, 900, 560)
    ov.mode, ov.board = "draw", "dark"
    return ov


cfg = load_config()

# ---------------------------------------------------------------- rehacer
ov = fresh(cfg)
drag(ov, line_pts((60, 60), (200, 90)))
drag(ov, line_pts((60, 160), (200, 190)))
key(ov, Qt.Key.Key_Z, CTRL)
check(len(ov.items) == 1, "Ctrl+Z quita el último trazo")
key(ov, Qt.Key.Key_Z, CTRL | SHIFT)
check(len(ov.items) == 2, "Ctrl+Shift+Z lo devuelve")
key(ov, Qt.Key.Key_Z, CTRL)
key(ov, Qt.Key.Key_Z, CTRL)
key(ov, Qt.Key.Key_Y, CTRL)
check(len(ov.items) == 1, "Ctrl+Y también rehace")
key(ov, Qt.Key.Key_E, text="e")
key(ov, Qt.Key.Key_Z, CTRL)
check(len(ov.items) == 1, "E se deshace")
key(ov, Qt.Key.Key_Z, CTRL | SHIFT)
check(len(ov.items) == 0, "y se rehace")
key(ov, Qt.Key.Key_Z, CTRL)
drag(ov, line_pts((300, 60), (400, 90)))
key(ov, Qt.Key.Key_Z, CTRL | SHIFT)
check(len(ov.items) == 2, "dibujar algo nuevo borra lo que se podía rehacer")

# ---------------------------------------------------------------- flecha curva
ov = fresh(cfg)
ov.board = None  # sin pizarra, para que no se pegue a la cuadrícula
mods = CTRL | SHIFT
mouse(ov, PRESS, 100, 400, mods)
for p in line_pts((100, 400), (300, 150), 20)[1:]:
    mouse(ov, MOVE, *p, mods)
key(ov, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)
key(ov, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)  # sin moverse: no duplica
for p in line_pts((300, 150), (520, 400), 20)[1:]:
    mouse(ov, MOVE, *p, mods)
mouse(ov, RELEASE, 520, 400, mods)
arrow = ov.items[-1]
check(arrow.kind == "arrow" and len(arrow.points) == 3, "Alt agrega un vértice a la flecha")
head = arrow._arrow_head()
check(head is not None and head[0] == QPointF(520, 400), "la punta queda en el final")
bb = arrow.path().boundingRect()
check(bb.top() < 160, "la curva pasa por el vértice")
# La punta apunta hacia abajo-derecha (sigue el último tramo), no en línea recta desde el inicio.
base = (head[1] + head[2]) / 2
check(base.y() < 400 and base.x() < 520, "la punta sigue la dirección de la curva")
check(eraser.hits(arrow, QPointF(300, 150), QPointF(300, 150), 10), "el borrador toca la curva")
pieces = eraser.cut(arrow, QPointF(300, 152), QPointF(300, 152), 10)
check(pieces is not None and len(pieces) >= 2, "la goma corta la flecha curva")

ov2 = fresh(cfg)
ov2.board = None
mouse(ov2, PRESS, 100, 100, SHIFT)
mouse(ov2, MOVE, 200, 100, SHIFT)
key(ov2, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)
mouse(ov2, MOVE, 300, 200, SHIFT)
mouse(ov2, RELEASE, 300, 200, SHIFT)
check(len(ov2.items[-1].points) == 3, "la línea recta (Shift) también se curva con Alt")

# ---------------------------------------------------------------- texto
ov = fresh(cfg)
ov.text_item = None
ov._start_text(QPointF(100, 100))
p0 = QPointF(ov.text_item.points[0])
mouse(ov, MOVE, 400, 300)
p1 = ov.text_item.points[0]
check(abs(p1.x() - 400) < 0.1 and abs((p1.y() - p0.y()) - 200) < 0.1, "el texto vacío sigue al mouse")
key(ov, Qt.Key.Key_H, text="h")
mouse(ov, MOVE, 600, 450)
check(ov.text_item.points[0] == p1, "ya escrito, el texto se queda quieto")

# ---------------------------------------------------------------- grosor recordado
s = QSettings("Pizarra Zoom", "Pizarra Zoom")
copia = {k: s.value(k) for k in s.allKeys()}
try:
    ov = Overlay(cfg, remember=True)
    ov.pen_width, ov.font_size, ov.eraser_radius, ov.color_key = 11.0, 52.0, 30.0, "G"
    ov._save_prefs()
    nuevo = Overlay(cfg, remember=True)
    check((nuevo.pen_width, nuevo.font_size, nuevo.eraser_radius, nuevo.color_key) == (11.0, 52.0, 30.0, "G"),
          "grosor, tamaño de texto, borrador y color se recuerdan")
    check(Overlay(cfg).pen_width == cfg.pen_width, "sin remember (pruebas) usa los del .env")
finally:
    s.clear()
    for k, v in copia.items():
        s.setValue(k, v)
    s.sync()

# ---------------------------------------------------------------- difuminar (X)
import capturas_demo as cd  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

ov = Overlay(cfg)
ov.setGeometry(0, 0, cd.W, cd.H)
ov.mode, ov.board, ov.shot = "draw", None, cd.fake_screen()
ov._bg_cache = ov._layer = None
before = ov.grab().toImage()
key(ov, Qt.Key.Key_X, text="x")
check(ov.blur_mode, "X activa el difuminado")
drag(ov, line_pts((40, 100), (260, 140), 10), CTRL)          # rectángulo sobre el menú
drag(ov, line_pts((420, 160), (900, 160), 30))                # trazo libre sobre una tarjeta
check(len(ov.items) == 2 and all(it.blur for it in ov.items), "Ctrl+arrastrar y arrastrar difuminan")
check(ov.items[0].kind == "rect" and ov.items[1].kind == "pen", "rectángulo y lápiz")
ov._layer = None
after = ov.grab().toImage()


def changed(img_a: QImage, img_b: QImage, x0, y0, x1, y1) -> int:
    n = 0
    for y in range(y0, y1, 3):
        for x in range(x0, x1, 3):
            if img_a.pixelColor(x, y) != img_b.pixelColor(x, y):
                n += 1
    return n


check(changed(before, after, 40, 100, 260, 140) > 50, "el texto bajo el rectángulo se difumina")
check(changed(before, after, 1200, 600, 1500, 800) == 0, "fuera de la zona no cambia nada")
key(ov, Qt.Key.Key_Z, CTRL)
check(len(ov.items) == 1, "Ctrl+Z quita el difuminado")
check(eraser.hits(ov.items[0], QPointF(150, 120), QPointF(150, 120), 2),
      "el borrador lo toca en cualquier parte del rectángulo")
check(eraser.cut(ov.items[0], QPointF(150, 120), QPointF(150, 120), 2) == [],
      "la goma lo quita entero")
key(ov, Qt.Key.Key_R, text="r")
check(not ov.blur_mode, "elegir un color vuelve a la pluma")
key(ov, Qt.Key.Key_Z, CTRL | SHIFT)


def ficha():
    """Una pantalla con datos que no quieres mostrar en un live (inventados)."""
    from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
    pm = QPixmap(820, 420)
    pm.fill(QColor("#F7F7F9"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("white"))
    p.setPen(QColor("#E2E2E8"))
    p.drawRoundedRect(30, 30, 760, 360, 14, 14)
    p.setPen(QColor("#2B2D33"))
    p.setFont(QFont("Segoe UI Semibold", 22))
    p.drawText(70, 95, "Ana López")
    p.setFont(QFont("Segoe UI", 17))
    rows = (("Correo", "ana.lopez@ejemplo.com"), ("Teléfono", "+52 55 1234 5678"),
            ("API key", "sk_live_51HxQ2bL9vT0d8kZ"))
    for i, (k, v) in enumerate(rows):
        p.setPen(QColor("#9A9AA5"))
        p.drawText(70, 170 + i * 70, k)
        p.setPen(QColor("#2B2D33"))
        p.drawText(230, 170 + i * 70, v)
    p.end()
    return pm


demo = Overlay(cfg)
demo.setGeometry(0, 0, 820, 420)
demo.mode, demo.board, demo.shot = "draw", None, ficha()
demo._bg_cache = demo._layer = None
antes = demo.grab()
key(demo, Qt.Key.Key_X, text="x")
drag(demo, line_pts((220, 140), (560, 185), 10), CTRL)       # rectángulo sobre el correo
drag(demo, line_pts((225, 302), (560, 302), 40))             # lápiz sobre la API key
despues = demo.grab()
from PySide6.QtGui import QColor, QPainter, QPixmap  # noqa: E402
lado = QPixmap(820 * 2 + 30, 420)
lado.fill(QColor("#1E2027"))
pp = QPainter(lado)
pp.drawPixmap(0, 0, antes)
pp.drawPixmap(850, 0, despues)
pp.end()
lado.save(str(ROOT / "docs" / "difuminar.png"))

# ---------------------------------------------------------------- imagen
from PySide6.QtGui import QColor  # noqa: E402
from pizarra.config import PALETTE  # noqa: E402
from pizarra.drawing import Item  # noqa: E402

demo = fresh(cfg)
demo.board = "dark"
P = QPointF
demo.items = [
    Item("arrow", QColor(PALETTE["O"][1]), 4, [P(120, 420), P(330, 150), P(560, 400)]),
    Item("arrow", QColor(PALETTE["A"][1]), 4, [P(600, 120), P(820, 160), P(700, 300), P(830, 440)]),
    Item("text", QColor("#F5F5F7"), 4, [P(120, 470)], text="Alt = vértice", font_size=32,
         font_family=cfg.font_family),
]
demo._layer = demo._bg_cache = None
demo.grab().save(str(ROOT / "docs" / "flecha-curva.png"))

print()
print("TODO BIEN" if not fallas else f"{len(fallas)} FALLAS")
sys.exit(1 if fallas else 0)
