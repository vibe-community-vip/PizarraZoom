# -*- coding: utf-8 -*-
"""Cómo se ve cada trazo: geometría, sombra suave, texto y la pizarra con puntos.

Aquí está todo lo "visual" del proyecto. Si quieres otra sombra, otras puntas
de flecha o esquinas más redondas, este es el archivo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QPainter,
                           QPainterPath, QPainterPathStroker, QPen, QPixmap, QPolygonF)

from .config import BOARDS

# Sombra suave: varias pasadas del mismo trazo, cada una más ancha y más
# transparente, desplazadas hacia abajo. Da el "despegue" de Miro sin un blur
# real (que costaría demasiado con trazos que se redibujan a cada movimiento).
# (ensanche extra en px, opacidad, desplazamiento vertical)
SHADOW_PASSES = ((11.0, 0.030, 4.0), (7.0, 0.045, 3.0), (4.0, 0.065, 2.2), (1.5, 0.085, 1.4))
# El texto lleva una sombra más corta y tenue: con la de los trazos se ve borroso.
TEXT_SHADOW_PASSES = ((5.0, 0.030, 2.4), (2.6, 0.050, 1.6), (0.8, 0.070, 1.0))
RECT_RADIUS = 7.0          # esquinas redondeadas de los rectángulos
TEXT_LETTER_SPACING = 0.4  # px extra entre letras (interletrado)
TEXT_WEIGHT = QFont.Weight.DemiBold
BLUR_STRENGTH = 18         # cuánto difumina X (la imagen se achica esta cantidad de veces)
BLUR_WIDTH_FACTOR = 7      # el lápiz difuminador es 7 veces más grueso que la pluma


@dataclass
class Item:
    kind: str                       # pen | line | rect | ellipse | arrow | text | poly
    color: QColor
    width: float
    # pen: todos; figuras: [inicio, fin]; línea/flecha con Alt: [inicio, vértices..., fin]
    points: list[QPointF] = field(default_factory=list)
    text: str = ""
    font_size: float = 30.0
    font_family: str = "Segoe UI Variable Display"
    highlight: bool = False
    neutral: bool = False           # tinta neutra: cambia de color con la pizarra
    blur: bool = False              # difuminado (X): no pinta color, difumina lo de abajo

    def blur_area(self) -> QPainterPath:
        """Zona que difumina: el trazo con su grosor, o el interior de la figura."""
        if self.kind in ("rect", "ellipse"):
            return self.path()
        stroker = QPainterPathStroker()
        stroker.setWidth(self.width)
        stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
        stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        area = stroker.createStroke(self.path())
        area.setFillRule(Qt.FillRule.WindingFill)
        return area

    # -- geometría ---------------------------------------------------------- #
    def path(self) -> QPainterPath:
        p = QPainterPath()
        pts = self.points
        if not pts:
            return p
        if self.kind == "pen":
            p.moveTo(pts[0])
            if len(pts) == 1:
                p.lineTo(pts[0] + QPointF(0.01, 0.01))  # un clic deja un punto
            elif len(pts) == 2:
                p.lineTo(pts[1])
            else:
                # Curva suave: cuadráticas por los puntos medios.
                for i in range(1, len(pts) - 1):
                    mid = (pts[i] + pts[i + 1]) / 2
                    p.quadTo(pts[i], mid)
                p.lineTo(pts[-1])
            return p
        if self.kind == "poly":  # punta de flecha suelta (queda al borrar con la goma)
            p.addPolygon(QPolygonF(pts))
            p.closeSubpath()
            return p
        a, b = pts[0], pts[-1]
        if self.kind in ("line", "arrow") and len(pts) > 2:
            # Línea o flecha con vértices (Alt): curva suave que pasa por cada uno.
            curve = _smooth(pts)
            if self.kind == "line":
                return curve
            head = self._arrow_head()
            if head is None:
                return curve
            base = (head[1] + head[2]) / 2
            cut_at = max(0.0, curve.length() - head_size(self, curve.length()))
            n = max(8, int(cut_at / 4))
            p.moveTo(a)
            for i in range(1, n + 1):
                p.lineTo(curve.pointAtPercent(curve.percentAtLength(cut_at * i / n)))
            p.lineTo(base)
            return p
        if self.kind == "line":
            p.moveTo(a)
            p.lineTo(b)
        elif self.kind == "rect":
            r = QRectF(a, b).normalized()
            rad = min(RECT_RADIUS, r.width() / 2, r.height() / 2)
            p.addRoundedRect(r, rad, rad)
        elif self.kind == "ellipse":
            p.addEllipse(QRectF(a, b).normalized())
        elif self.kind == "arrow":
            p.moveTo(a)
            p.lineTo(self._arrow_shaft_end())
        return p

    def _arrow_head(self) -> QPolygonF | None:
        a, b = self.points[0], self.points[-1]
        length = math.hypot(b.x() - a.x(), b.y() - a.y())
        if len(self.points) > 2:
            # Flecha curva: la punta sigue la dirección del último tramo de la curva.
            curve = _smooth(self.points)
            length = curve.length()
            if length < 1:
                return None
            a = curve.pointAtPercent(curve.percentAtLength(max(0.0, length - head_size(self, length))))
        dx, dy = b.x() - a.x(), b.y() - a.y()
        d = math.hypot(dx, dy)
        if length < 1 or d < 1e-6:
            return None
        ux, uy = dx / d, dy / d
        size = head_size(self, length)
        half = size * 0.55
        base = QPointF(b.x() - ux * size, b.y() - uy * size)
        return QPolygonF([b,
                          QPointF(base.x() - uy * half, base.y() + ux * half),
                          QPointF(base.x() + uy * half, base.y() - ux * half)])

    def _arrow_shaft_end(self) -> QPointF:
        head = self._arrow_head()
        if head is None:
            return self.points[-1]
        # La línea termina dentro de la punta para que no asome por el vértice.
        return (head[1] + head[2]) / 2

    def text_path(self) -> QPainterPath:
        font = make_font(self.font_family, self.font_size)
        fm = QFontMetricsF(font)
        path = QPainterPath()
        origin = self.points[0]
        for i, line in enumerate(self.text.split("\n")):
            path.addText(QPointF(origin.x(), origin.y() + fm.ascent() + i * fm.lineSpacing()), font, line)
        return path

    def bounds(self) -> QRectF:
        pad = self.width * 4 + 16
        if self.kind == "text":
            return self.text_path().boundingRect().adjusted(-pad, -pad, pad, pad)
        r = self.path().boundingRect()
        if self.kind == "arrow" and self._arrow_head() is not None:
            r = r.united(self._arrow_head().boundingRect())
        return r.adjusted(-pad, -pad, pad, pad)


def head_size(item: Item, length: float) -> float:
    """Largo de la punta de flecha: crece con el grosor, sin pasar del 90 % del trazo."""
    return min(max(14.0, item.width * 3.6), length * 0.9)


def _smooth(pts: list[QPointF]) -> QPainterPath:
    """Curva suave que pasa por todos los puntos (Catmull-Rom convertida a Bézier)."""
    path = QPainterPath(pts[0])
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        path.cubicTo(p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6, p2)
    return path


def make_font(family: str, size: float) -> QFont:
    font = QFont()
    font.setFamilies([family, "Segoe UI Variable Display", "Inter", "Segoe UI"])
    font.setPixelSize(max(6, int(round(size))))
    font.setWeight(TEXT_WEIGHT)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, TEXT_LETTER_SPACING)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return font


def _pen(color: QColor, width: float) -> QPen:
    pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    return pen


def blurred(pm: QPixmap, strength: int = BLUR_STRENGTH) -> QPixmap:
    """Versión difuminada de toda la imagen: se achica y se vuelve a agrandar
    suavizando. Mucho más barato que un blur real y tapa bien el texto."""
    w, h = pm.width(), pm.height()
    smooth = Qt.TransformationMode.SmoothTransformation
    ignore = Qt.AspectRatioMode.IgnoreAspectRatio
    small = pm.scaled(max(1, w // strength), max(1, h // strength), ignore, smooth)
    mid = small.scaled(max(1, w // 4), max(1, h // 4), ignore, smooth)
    out = mid.scaled(w, h, ignore, smooth)
    out.setDevicePixelRatio(pm.devicePixelRatio())
    return out


def paint_item(p: QPainter, item: Item, shadow: bool = True, blur_src: QPixmap | None = None) -> None:
    if item.blur:
        # El difuminado copia, dentro de su forma, la imagen ya difuminada de lo
        # que hay debajo (`blur_src`, del tamaño de la ventana).
        if blur_src is not None and item.points:
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setClipPath(item.blur_area())
            p.drawPixmap(QPointF(0, 0), blur_src)
            p.restore()
        return
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    if item.kind == "text":
        _paint_text(p, item, shadow)
        p.restore()
        return

    color = QColor(item.color)
    width = item.width
    if item.highlight:
        color.setAlphaF(0.38)
        width = item.width * 4
        shadow = False

    path = item.path()
    head = item._arrow_head() if item.kind == "arrow" else None
    if item.kind == "poly":
        head, path = QPolygonF(item.points), QPainterPath()

    if shadow:
        for grow, alpha, dy in SHADOW_PASSES:
            sc = QColor(0, 0, 0)
            sc.setAlphaF(alpha)
            p.save()
            p.translate(0, dy)
            p.setPen(_pen(sc, width + grow))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            if head is not None:
                p.setBrush(QBrush(sc))
                p.drawPolygon(head)
            p.restore()

    p.setPen(_pen(color, width))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    if head is not None:
        p.setPen(_pen(color, max(2.0, width * 0.6)))
        p.setBrush(QBrush(color))
        p.drawPolygon(head)
    p.restore()


def _paint_text(p: QPainter, item: Item, shadow: bool) -> None:
    if not item.text:
        return
    path = item.text_path()
    if shadow:
        stroker = QPainterPathStroker()
        stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
        stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        scale = item.font_size / 30.0
        for grow, alpha, dy in TEXT_SHADOW_PASSES:
            stroker.setWidth(grow * scale)
            halo = stroker.createStroke(path).united(path)
            sc = QColor(0, 0, 0)
            sc.setAlphaF(alpha)
            p.save()
            p.translate(0, dy * scale)
            p.fillPath(halo, sc)
            p.restore()
    p.fillPath(path, item.color)


def paint_board(p: QPainter, rect: QRectF, board: str, spacing: int) -> None:
    spec = BOARDS[board]
    p.fillRect(rect, QColor(spec["bg"]))
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(*spec["dot"]))
    r = 1.3
    y = spacing
    while y < rect.bottom():
        x = spacing
        while x < rect.right():
            p.drawEllipse(QPointF(x, y), r, r)
            x += spacing
        y += spacing
    p.restore()


def snap(point: QPointF, spacing: int) -> QPointF:
    return QPointF(round(point.x() / spacing) * spacing, round(point.y() / spacing) * spacing)
