# -*- coding: utf-8 -*-
"""Borrador: geometría para borrar trazos completos o solo el pedazo que tocas.

- `hits(item, a, b, r)`: ¿el barrido del borrador (círculo de radio r que va de a
  a b) toca este trazo? Lo usa el borrador de línea completa (B).
- `cut(item, a, b, r)`: devuelve los pedazos que sobreviven al barrido, o None si
  no tocó nada. Lo usa la goma (Shift+B). Las figuras (rectángulo, elipse, flecha)
  se convierten en trazos libres al cortarlas; la punta de la flecha se borra
  entera si el borrador la toca.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPolygonF

from .drawing import Item

STEP = 1.5  # px entre puntos al convertir una figura en línea


def _seg_dist(p: QPointF, a: QPointF, b: QPointF) -> float:
    ax, ay, bx, by = a.x(), a.y(), b.x(), b.y()
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(p.x() - ax, p.y() - ay)
    t = max(0.0, min(1.0, ((p.x() - ax) * dx + (p.y() - ay) * dy) / l2))
    return math.hypot(p.x() - (ax + t * dx), p.y() - (ay + t * dy))


def _sweep_rect(a: QPointF, b: QPointF, r: float) -> QRectF:
    return QRectF(a, b).normalized().adjusted(-r, -r, r, r)


def _visible_width(item: Item) -> float:
    return item.width * 4 if item.highlight else item.width


def _polylines(item: Item) -> list[list[QPointF]]:
    """El trazo como listas de puntos densas (curvas ya aplanadas)."""
    if item.kind == "pen":
        raw = [list(item.points)]
    else:
        raw = [list(poly) for poly in item.path().toSubpathPolygons()]
    out = []
    for poly in raw:
        if not poly:
            continue
        dense = [poly[0]]
        for q in poly[1:]:
            p = dense[-1]
            n = int(math.hypot(q.x() - p.x(), q.y() - p.y()) // STEP)
            for i in range(1, n + 1):
                t = i / (n + 1)
                dense.append(QPointF(p.x() + (q.x() - p.x()) * t, p.y() + (q.y() - p.y()) * t))
            dense.append(q)
        out.append(dense)
    return out


def _head_hit(item: Item, a: QPointF, b: QPointF, r: float) -> bool:
    head = item._arrow_head() if item.kind == "arrow" and item.points else None
    if head is None:
        return False
    if head.containsPoint(a, Qt.FillRule.OddEvenFill) or head.containsPoint(b, Qt.FillRule.OddEvenFill):
        return True
    pts = list(head)
    reach = r + item.width / 2
    return any(_seg_dist(pts[i], a, b) <= reach for i in range(3)) or any(
        _seg_dist(a, pts[i], pts[(i + 1) % 3]) <= reach for i in range(3))


def hits(item: Item, a: QPointF, b: QPointF, r: float) -> bool:
    if item.blur and item.kind in ("rect", "ellipse"):
        # Un rectángulo difuminado se borra tocándolo en cualquier parte, no solo el borde.
        area = item.blur_area()
        if area.contains(a) or area.contains(b):
            return True
    if item.kind == "text":
        return item.text_path().boundingRect().intersects(_sweep_rect(a, b, r))
    if not item.bounds().intersects(_sweep_rect(a, b, r)):
        return False
    if item.kind == "poly":
        return QPolygonF(item.points).containsPoint(a, Qt.FillRule.OddEvenFill) or any(
            _seg_dist(p, a, b) <= r for p in item.points)
    reach = r + _visible_width(item) / 2
    for poly in _polylines(item):
        if any(_seg_dist(p, a, b) <= reach for p in poly):
            return True
    return _head_hit(item, a, b, r)


def cut(item: Item, a: QPointF, b: QPointF, r: float) -> list[Item] | None:
    """Pedazos que quedan después de pasar la goma, o None si no tocó nada."""
    if item.kind in ("text", "poly") or item.blur:
        # El texto, las puntas sueltas y el difuminado se borran enteros con la goma.
        return [] if hits(item, a, b, r) else None
    if not item.bounds().intersects(_sweep_rect(a, b, r)):
        return None
    reach = r + _visible_width(item) / 2
    touched = False
    pieces: list[Item] = []
    for poly in _polylines(item):
        run: list[QPointF] = []
        for p in poly:
            if _seg_dist(p, a, b) <= reach:
                touched = True
                if len(run) >= 2:
                    pieces.append(_piece(item, run))
                run = []
            else:
                run.append(p)
        if len(run) >= 2:
            pieces.append(_piece(item, run))
    head_gone = _head_hit(item, a, b, r)
    if not touched and not head_gone:
        return None
    if item.kind == "arrow" and not head_gone:
        head = item._arrow_head()
        if head is not None:
            pieces.append(Item("poly", item.color, item.width, list(head), neutral=item.neutral))
    return pieces


def _piece(item: Item, pts: list[QPointF]) -> Item:
    return Item("pen", item.color, item.width, list(pts), highlight=item.highlight,
                neutral=item.neutral)
