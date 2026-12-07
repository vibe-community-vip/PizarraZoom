# -*- coding: utf-8 -*-
"""Genera las imágenes de muestra de docs/ con el mismo código que pinta la app.

Uso:  python scripts/capturas_demo.py
Sirve para revisar cambios de estilo (colores, sombra, tipografía) sin tener que
abrir la app y dibujar a mano: corre esto y mira los PNG de docs/.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pizarra.config import PALETTE, load_config  # noqa: E402
from pizarra.drawing import Item  # noqa: E402
from pizarra.overlay import Overlay  # noqa: E402

W, H = 1600, 900
OUT = ROOT / "docs"


def C(key: str) -> QColor:
    return QColor(PALETTE[key][1])


def wobbly(cx, cy, rx, ry, turns=1.08, n=90):
    import math
    pts = []
    for i in range(n):
        t = i / (n - 1) * turns * 2 * math.pi
        wob = 1 + 0.035 * math.sin(t * 3.0)
        pts.append(QPointF(cx + rx * wob * math.cos(t - 2.6), cy + ry * wob * math.sin(t - 2.6)))
    return pts


def scene(cfg, neutral: QColor) -> list[Item]:
    f = cfg.font_family
    it = []
    it.append(Item("text", neutral, 4, [QPointF(112, 84)], text="Cómo llega un lead", font_size=46, font_family=f))
    boxes = [(112, 252, "Anuncio", "B"), (616, 252, "WhatsApp", "G"), (1120, 252, "Venta", "P")]
    for x, y, label, key in boxes:
        it.append(Item("rect", C(key), 4, [QPointF(x, y), QPointF(x + 364, y + 168)]))
        it.append(Item("text", neutral, 4, [QPointF(x + 36, y + 58)], text=label, font_size=36, font_family=f))
    it.append(Item("arrow", C("O"), 4, [QPointF(494, 336), QPointF(598, 336)]))
    it.append(Item("arrow", C("O"), 4, [QPointF(998, 336), QPointF(1102, 336)]))
    it.append(Item("pen", C("R"), 4, wobbly(798, 336, 232, 118)))
    it.append(Item("arrow", C("R"), 4, [QPointF(798, 616), QPointF(798, 486)]))
    it.append(Item("text", C("R"), 4, [QPointF(650, 640)], text="aquí se pierde el 60 %", font_size=34, font_family=f))
    it.append(Item("ellipse", C("G"), 4, [QPointF(1176, 588), QPointF(1400, 756)]))
    it.append(Item("text", C("G"), 4, [QPointF(1226, 648)], text="+ ventas", font_size=32, font_family=f))
    it.append(Item("line", neutral, 4, [QPointF(112, 812), QPointF(1484, 812)]))
    return it


def render(board: str | None, name: str, background: QPixmap | None = None) -> None:
    cfg = load_config()
    ov = Overlay(cfg)
    ov.setGeometry(0, 0, W, H)
    ov.shot = background
    ov.board = board
    ov.zoom = ov.zoom_target = 1.0
    neutral = QColor("#F5F5F7") if board == "dark" else QColor("#2B2D33")
    ov.items = scene(cfg, neutral)
    ov._layer = None
    ov._bg_cache = None
    pm = ov.grab()
    OUT.mkdir(exist_ok=True)
    pm.save(str(OUT / name))
    print("guardado", OUT / name, pm.size().toTuple(), pm.devicePixelRatio())


def zoomit_style() -> None:
    """Cómo se veía lo mismo en ZoomIt: rojo puro, sin sombra, fondo negro."""
    pm = QPixmap(W, H)
    pm.fill(QColor("#000000"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    red = QColor("#FF0000")
    p.setPen(QPen(red, 4))
    from PySide6.QtGui import QFont
    font = QFont("Arial", 30)
    p.setFont(font)
    p.drawText(112, 130, "Cómo llega un lead")
    for x in (112, 588, 1064):
        p.drawRect(x, 252, 392, 168)
    p.setFont(QFont("Arial", 26))
    for x, label in ((148, "Anuncio"), (624, "WhatsApp"), (1100, "Venta")):
        p.drawText(x, 346, label)
    p.drawLine(532, 336, 574, 336)
    p.drawLine(1008, 336, 1050, 336)
    p.drawText(640, 680, "aquí se pierde el 60 %")
    p.end()
    pm.save(str(OUT / "antes-zoomit.png"))


def fake_screen() -> QPixmap:
    """Una "pantalla" de ejemplo (un editor) para la muestra de dibujo sobre captura."""
    pm = QPixmap(W, H)
    pm.fill(QColor("#F7F7F9"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.fillRect(0, 0, W, 56, QColor("#E9E9EE"))
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        p.setBrush(QColor(c))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(28 + i * 22, 28), 7, 7)
    p.fillRect(0, 56, 300, H, QColor("#EFEFF3"))
    p.setPen(QColor("#9A9AA5"))
    from PySide6.QtGui import QFont
    p.setFont(QFont("Segoe UI", 15))
    for i, t in enumerate(("Bandeja", "Contactos", "Campañas", "Pipeline", "Ajustes")):
        p.drawText(40, 120 + i * 48, t)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(QColor("#E2E2E8"))
    for r in range(4):
        p.drawRoundedRect(360, 100 + r * 190, 1180, 160, 14, 14)
    p.end()
    return pm


if __name__ == "__main__":
    app = QApplication(sys.argv)
    render("dark", "pizarra-oscura.png")
    render("light", "pizarra-clara.png")
    render(None, "sobre-pantalla.png", fake_screen())
    zoomit_style()
