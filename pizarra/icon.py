# -*- coding: utf-8 -*-
"""Ícono de la app, dibujado en código (no hay que cargar archivos)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap


def make_pixmap(size: int = 64) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    s = size / 64
    # Lienzo gris oscuro con esquinas redondeadas, como la pizarra.
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1E2027"))
    p.drawRoundedRect(QRectF(2 * s, 2 * s, 60 * s, 60 * s), 14 * s, 14 * s)
    # Puntitos de la cuadrícula.
    p.setBrush(QColor(255, 255, 255, 55))
    for gx in (16, 32, 48):
        for gy in (16, 32, 48):
            p.drawEllipse(QPointF(gx * s, gy * s), 1.6 * s, 1.6 * s)
    # Trazo con degradado coral -> violeta.
    grad = QLinearGradient(QPointF(12 * s, 44 * s), QPointF(52 * s, 20 * s))
    grad.setColorAt(0, QColor("#FF6B6B"))
    grad.setColorAt(0.5, QColor("#FFB547"))
    grad.setColorAt(1, QColor("#A47CFF"))
    path = QPainterPath(QPointF(13 * s, 42 * s))
    path.cubicTo(QPointF(22 * s, 20 * s), QPointF(30 * s, 52 * s), QPointF(38 * s, 32 * s))
    path.cubicTo(QPointF(42 * s, 22 * s), QPointF(47 * s, 22 * s), QPointF(51 * s, 24 * s))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(0, 0, 0, 90), 9 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.translate(0, 1.5 * s)
    p.drawPath(path)
    p.translate(0, -1.5 * s)
    p.setPen(QPen(grad, 6.5 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPath(path)
    p.end()
    return pm


def make_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 256):
        icon.addPixmap(make_pixmap(size))
    return icon
