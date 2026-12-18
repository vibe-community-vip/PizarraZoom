# -*- coding: utf-8 -*-
"""La ventana que cubre la pantalla: zoom, dibujo, texto y pizarras.

Estados:
- "zoom": la captura ampliada sigue al mouse (Alt+1). Rueda o flechas cambian
  el nivel. Un clic (o cualquier tecla de dibujo) fija el encuadre y pasa a dibujo.
- "draw": se dibuja encima del encuadre fijo (Alt+2 entra directo aquí, sin zoom).
- Con un texto abierto (tecla T), lo que tecleas va al texto hasta Esc.

Coordenadas: todo se guarda en píxeles lógicos de la ventana; Qt multiplica por
el DPI del monitor al pintar, así que se ve nítido en pantallas al 125 % o 150 %.
"""
from __future__ import annotations

import ctypes
import time
import traceback
from contextlib import contextmanager
from datetime import datetime

from PySide6.QtCore import QElapsedTimer, QPoint, QPointF, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QCursor, QFontMetricsF, QGuiApplication, QKeyEvent,
                           QPainter, QPen, QPixmap)
from PySide6.QtWidgets import QWidget

from .config import NEUTRAL_ON_DARK, NEUTRAL_ON_LIGHT, PALETTE, Config
from . import eraser
from .drawing import BLUR_WIDTH_FACTOR, Item, blurred, make_font, paint_board, paint_item, snap

ZOOM_STEP = 1.25
ZOOM_MIN, ZOOM_MAX = 1.0, 16.0
ANIM_IN_MS = 190
ANIM_OUT_MS = 240


def _ease_out(t: float) -> float:
    return 1 - (1 - t) ** 3


class Overlay(QWidget):
    opened = Signal()
    closed = Signal()
    toast = Signal(str)

    def __init__(self, cfg: Config, remember: bool = False) -> None:
        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                 | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint)
        super().__init__(None, flags)
        self.cfg = cfg
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWindowTitle("Pizarra Zoom")
        self.winId()  # crea la ventana nativa ya, para que el primer atajo no tarde

        self.shot: QPixmap | None = None
        self.mode = "draw"
        self.zoom = 1.0           # nivel que se ve ahora (animado)
        self.zoom_target = 1.0
        self.anchor = QPointF()   # punto que queda fijo al hacer zoom
        self.board: str | None = None
        self.items: list[Item] = []
        self.current: Item | None = None
        self.text_item: Item | None = None
        self.color_key = cfg.pen_color
        self.pen_width = cfg.pen_width
        self.font_size = cfg.font_size
        self.tab_down = False
        self._highlight = False
        self._entry_click = False
        self.eraser: str | None = None   # None | "stroke" (B) | "segment" (Shift+B)
        self.eraser_radius = 14.0
        self.blur_mode = False                # X: lápiz y figuras que difuminan
        self._blur_src: QPixmap | None = None  # lo de abajo ya difuminado, mientras arrastras
        self.history: list[list[Item]] = []   # fotos de `items` para Ctrl+Z
        self.future: list[list[Item]] = []    # lo deshecho, para Ctrl+Shift+Z / Ctrl+Y
        self._erase_before: list[Item] | None = None
        self._erase_last: QPointF | None = None
        self.closing = False
        self._close_composite: QPixmap | None = None
        self._close_from = 1.0

        self._bg_cache: QPixmap | None = None
        self._layer: QPixmap | None = None

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(8)
        self._anim_timer.timeout.connect(self._anim_tick)
        self._anim_clock = QElapsedTimer()
        self._anim_from = 1.0
        self._anim_to = 1.0
        self._anim_ms = ANIM_IN_MS

        self._caret_on = True
        self._caret = QTimer(self)
        self._caret.setInterval(530)
        self._caret.timeout.connect(self._blink)
        self.remember = remember
        if remember:
            self._load_prefs()

    # ===================================================================== #
    # Abrir / cerrar
    # ===================================================================== #
    def open(self, screen, shot: QPixmap, mode: str, cursor_local: QPointF) -> None:
        self.shot = shot
        self.mode = mode
        self.items.clear()
        self.current = None
        self.text_item = None
        self.board = None
        self.closing = False
        self._close_composite = None
        self.anchor = QPointF(cursor_local)
        # Color, grosor y tamaños NO se reinician: se conservan entre aperturas
        # (y entre reinicios, ver _save_prefs), igual que en ZoomIt.
        self.tab_down = False
        self._highlight = False
        self.eraser = None
        self.blur_mode = False
        self._blur_src = None
        self.history = []
        self.future = []
        self._erase_before = self._erase_last = None

        geo = screen.geometry()
        if self.screen() is not screen:
            self.setScreen(screen)
        self.setGeometry(geo)
        self._layer = None
        self._bg_cache = None

        if mode == "zoom":
            self.zoom_target = self.cfg.zoom_level
            if self.cfg.animate:
                self.zoom = 1.0
                self._start_anim(1.0, self.zoom_target, ANIM_IN_MS)
            else:
                self.zoom = self.zoom_target
        else:
            self.zoom = self.zoom_target = 1.0
        self._update_cursor()
        self.show()
        self.raise_()
        self.activateWindow()
        self._grab_focus()
        # Windows puede negar el foco si la tecla soltada del atajo ya llegó a
        # otra app (pasa con atajos rápidos o enviados por SendInput). Se revisa
        # otra vez en cuanto la ventana termina de mostrarse.
        for ms in (30, 120, 300):
            QTimer.singleShot(ms, self._ensure_focus)
        self.opened.emit()

    def _grab_focus(self) -> bool:
        ok = _force_foreground(int(self.winId()))
        self.setFocus()
        return ok

    def _ensure_focus(self) -> None:
        if self.isVisible() and not self.closing and not _is_foreground(int(self.winId())):
            self._grab_focus()

    def escape(self) -> None:
        """Esc: termina el texto que se escribe o cierra. También llega como atajo
        global mientras la ventana está abierta (por si no tiene el foco)."""
        if not self.isVisible() or self.closing:
            return
        if self.text_item is not None:
            self._commit_text()
            self._grab_focus()
        else:
            self.request_close()

    def request_close(self) -> None:
        if not self.isVisible() or self.closing:
            return
        self._commit_text()
        if self.cfg.animate and self.zoom > 1.01 and self.board is None:
            # Zoom-out tipo telescopio: la imagen (con lo dibujado) se encoge
            # hasta volver a su lugar en la pantalla real.
            self._close_composite = self.grab()
            self._close_from = self.zoom
            self.closing = True
            self._start_anim(self.zoom, 1.0, ANIM_OUT_MS)
        else:
            self._finish_close()

    def _finish_close(self) -> None:
        self._anim_timer.stop()
        self._caret.stop()
        self.hide()
        self.closing = False
        self.shot = None
        self._bg_cache = self._layer = self._close_composite = None
        self.items.clear()
        if self.remember:
            self._save_prefs()
        self.closed.emit()

    # Lo que se recuerda entre aperturas y reinicios (registro: HKCU\Software\Pizarra Zoom).
    def _load_prefs(self) -> None:
        s = QSettings("Pizarra Zoom", "Pizarra Zoom")

        def num(key: str, default: float, lo: float, hi: float) -> float:
            try:
                return max(lo, min(hi, float(s.value(key, default))))
            except (TypeError, ValueError):
                return default

        self.pen_width = num("pen_width", self.pen_width, 1.0, 40.0)
        self.font_size = num("font_size", self.font_size, 10.0, 200.0)
        self.eraser_radius = num("eraser_radius", self.eraser_radius, 4.0, 80.0)
        color = str(s.value("color", self.color_key))
        if color in PALETTE:
            self.color_key = color

    def _save_prefs(self) -> None:
        s = QSettings("Pizarra Zoom", "Pizarra Zoom")
        s.setValue("pen_width", self.pen_width)
        s.setValue("font_size", self.font_size)
        s.setValue("eraser_radius", self.eraser_radius)
        s.setValue("color", self.color_key)

    # ===================================================================== #
    # Animación de zoom
    # ===================================================================== #
    def _start_anim(self, start: float, end: float, ms: int) -> None:
        self._anim_from, self._anim_to, self._anim_ms = start, end, ms
        self._anim_clock.start()
        self._anim_timer.start()

    def _anim_tick(self) -> None:
        t = min(1.0, self._anim_clock.elapsed() / self._anim_ms)
        self.zoom = self._anim_from + (self._anim_to - self._anim_from) * _ease_out(t)
        self._bg_cache = None
        self.update()
        if t >= 1.0:
            self._anim_timer.stop()
            if self.closing:
                self._finish_close()

    def _set_zoom_target(self, value: float) -> None:
        value = max(ZOOM_MIN, min(ZOOM_MAX, value))
        if abs(value - self.zoom_target) < 1e-3:
            return
        self.zoom_target = value
        if self.cfg.animate:
            self._start_anim(self.zoom, value, 140)
        else:
            self.zoom = value
            self._bg_cache = None
            self.update()

    def src_rect(self, zoom: float) -> QRectF:
        """Qué parte de la captura se ve con este zoom.

        El punto bajo el cursor queda bajo el cursor (como ZoomIt): al mover el
        mouse hacia un borde se llega exactamente al borde de la pantalla.
        """
        w, h = self.width(), self.height()
        k = 1 - 1 / zoom
        return QRectF(self.anchor.x() * k, self.anchor.y() * k, w / zoom, h / zoom)

    # ===================================================================== #
    # Pintado
    # ===================================================================== #
    def _background(self) -> QPixmap:
        if self._bg_cache is not None:
            return self._bg_cache
        dpr = self.devicePixelRatioF()
        pm = QPixmap(round(self.width() * dpr), round(self.height() * dpr))
        pm.setDevicePixelRatio(dpr)
        rect = QRectF(self.rect())
        with _painter(pm) as p:
            if self.board:
                paint_board(p, rect, self.board, self.cfg.grid_spacing)
            elif self.shot is not None:
                sd = self.shot.devicePixelRatio()
                src = self.src_rect(self.zoom)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self.zoom > 1.001)
                p.drawPixmap(rect, self.shot, QRectF(src.x() * sd, src.y() * sd,
                                                     src.width() * sd, src.height() * sd))
        self._bg_cache = pm
        return pm

    def _layer_pixmap(self) -> QPixmap:
        if self._layer is None:
            dpr = self.devicePixelRatioF()
            pm = QPixmap(round(self.width() * dpr), round(self.height() * dpr))
            pm.setDevicePixelRatio(dpr)
            pm.fill(Qt.GlobalColor.transparent)
            with _painter(pm) as p:
                for it in self.items:
                    src = None
                    if it.blur:
                        # El difuminado necesita ver lo que hay debajo hasta este punto.
                        p.end()
                        src = blurred(self._composite(pm))
                        p.begin(pm)
                    _safe_paint(p, it, self.cfg.shadow, src)
            self._layer = pm
        return self._layer

    def _composite(self, layer: QPixmap | None) -> QPixmap:
        """Fondo + lo dibujado (lo que ves), para difuminarlo."""
        pm = self._background().copy()
        if layer is not None:
            with _painter(pm) as p:
                p.drawPixmap(0, 0, layer)
        return pm

    def paintEvent(self, _event) -> None:
        # Un error aquí no debe dejar el QPainter abierto: con pythonw no se ve
        # la excepción y un pintor colgado puede tumbar el proceso más tarde.
        try:
            with _painter(self) as p:
                if self.closing and self._close_composite is not None and self.shot is not None:
                    self._paint_telescope(p)
                    return
                p.drawPixmap(0, 0, self._background())
                if self.items:
                    p.drawPixmap(0, 0, self._layer_pixmap())
                if self.current is not None:
                    _safe_paint(p, self.current, self.cfg.shadow, self._blur_src)
                if self.text_item is not None:
                    _safe_paint(p, self.text_item, self.cfg.shadow)
                    self._paint_caret(p)
        except Exception:
            traceback.print_exc()

    def _paint_telescope(self, p: QPainter) -> None:
        z = self.zoom
        sd = self.shot.devicePixelRatio()
        src = self.src_rect(z)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawPixmap(QRectF(self.rect()), self.shot,
                     QRectF(src.x() * sd, src.y() * sd, src.width() * sd, src.height() * sd))
        # El encuadre que se veía al cerrar, ubicado donde cae con el zoom actual.
        src0 = self.src_rect(self._close_from)
        a = self.anchor

        def to_view(x: float, y: float) -> QPointF:
            return QPointF((x - a.x()) * z + a.x(), (y - a.y()) * z + a.y())

        target = QRectF(to_view(src0.left(), src0.top()), to_view(src0.right(), src0.bottom()))
        p.drawPixmap(target, self._close_composite, QRectF(self._close_composite.rect()))

    def _paint_caret(self, p: QPainter) -> None:
        if not self._caret_on:
            return
        it = self.text_item
        fm = QFontMetricsF(make_font(it.font_family, it.font_size))
        lines = it.text.split("\n")
        x = it.points[0].x() + fm.horizontalAdvance(lines[-1]) + 3
        y = it.points[0].y() + (len(lines) - 1) * fm.lineSpacing()
        pen = QPen(it.color, max(2.0, it.font_size / 14))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(pen)
        p.drawLine(QPointF(x, y + fm.ascent() * 0.12), QPointF(x, y + fm.ascent() + fm.descent() * 0.6))

    def _blink(self) -> None:
        self._caret_on = not self._caret_on
        if self.text_item is not None:
            self.update()

    # ===================================================================== #
    # Colores, grosor, cursor
    # ===================================================================== #
    def _color(self) -> QColor:
        name, hexcolor = PALETTE[self.color_key]
        if hexcolor is None:  # neutro
            hexcolor = NEUTRAL_ON_LIGHT if self.board == "light" else NEUTRAL_ON_DARK
        return QColor(hexcolor)

    def _update_cursor(self) -> None:
        if self.mode == "zoom":
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return
        if self.text_item is not None:
            self.setCursor(Qt.CursorShape.IBeamCursor)
            return
        if self.eraser is not None:
            self._eraser_cursor()
            return
        if self.blur_mode:
            self._blur_cursor()
            return
        dpr = self.devicePixelRatioF() or 1.0
        d = max(12.0, self.pen_width + 8)
        pm = QPixmap(round((d + 4) * dpr), round((d + 4) * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        c = (d + 4) / 2
        p.setPen(QPen(QColor(0, 0, 0, 110), 3.2))
        p.drawEllipse(QPointF(c, c), d / 2, d / 2)
        p.setPen(QPen(self._color(), 1.8))
        p.drawEllipse(QPointF(c, c), d / 2, d / 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._color())
        p.drawEllipse(QPointF(c, c), 1.6, 1.6)
        p.end()
        self.setCursor(QCursor(pm, round(c), round(c)))

    def _blur_width(self) -> float:
        return self.pen_width * BLUR_WIDTH_FACTOR

    def _blur_cursor(self) -> None:
        """Círculo punteado del ancho del lápiz difuminador, con un punto al centro."""
        dpr = self.devicePixelRatioF() or 1.0
        r = self._blur_width() / 2
        size = 2 * r + 6
        pm = QPixmap(round(size * dpr), round(size * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        c = QPointF(size / 2, size / 2)
        p.setBrush(QColor(255, 255, 255, 30))
        p.setPen(QPen(QColor(0, 0, 0, 120), 3.0))
        p.drawEllipse(c, r, r)
        dots = QPen(QColor(255, 255, 255, 235), 1.6, Qt.PenStyle.DotLine)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(dots)
        p.drawEllipse(c, r, r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawEllipse(c, 1.8, 1.8)
        p.end()
        self.setCursor(QCursor(pm, round(size / 2), round(size / 2)))

    def _set_blur(self, on: bool) -> None:
        self.blur_mode = on
        if on:
            self.eraser = None
            self.toast.emit("difuminar (Ctrl = rectángulo, Tab = elipse)")
        self._update_cursor()

    def _eraser_cursor(self) -> None:
        """Círculo del tamaño real del borrador. Con una × si borra la línea completa."""
        dpr = self.devicePixelRatioF() or 1.0
        r = self.eraser_radius
        size = 2 * r + 6
        pm = QPixmap(round(size * dpr), round(size * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        c = QPointF(size / 2, size / 2)
        p.setBrush(QColor(255, 255, 255, 40))
        p.setPen(QPen(QColor(0, 0, 0, 120), 3.0))
        p.drawEllipse(c, r, r)
        p.setBrush(Qt.BrushStyle.NoBrush)
        dash = QPen(QColor(255, 255, 255, 235), 1.6)
        if self.eraser == "stroke":
            dash.setStyle(Qt.PenStyle.DashLine)
        p.setPen(dash)
        p.drawEllipse(c, r, r)
        if self.eraser == "stroke":
            k = min(5.0, r * 0.45)
            for pen in (QPen(QColor(0, 0, 0, 120), 3.2), QPen(QColor(255, 255, 255, 235), 1.6)):
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawLine(c + QPointF(-k, -k), c + QPointF(k, k))
                p.drawLine(c + QPointF(-k, k), c + QPointF(k, -k))
        p.end()
        self.setCursor(QCursor(pm, round(size / 2), round(size / 2)))

    def _set_eraser(self, kind: str | None) -> None:
        self.eraser = kind
        self._update_cursor()
        if kind:
            self.toast.emit("borrador: línea completa" if kind == "stroke" else "borrador: goma")

    def _erase(self, a: QPointF, b: QPointF) -> None:
        r = self.eraser_radius
        out: list[Item] = []
        changed = False
        for it in self.items:
            if self.eraser == "stroke":
                if eraser.hits(it, a, b, r):
                    changed = True
                    continue
                out.append(it)
            else:
                pieces = eraser.cut(it, a, b, r)
                if pieces is None:
                    out.append(it)
                else:
                    changed = True
                    out.extend(pieces)
        if changed:
            self.items = out
            self._layer = None
            self.update()

    def _change_width(self, delta: float) -> None:
        if self.eraser is not None and self.text_item is None:
            self.eraser_radius = max(4.0, min(80.0, self.eraser_radius + delta * 3))
            self._update_cursor()
            return
        if self.text_item is not None:
            self.text_item.font_size = max(10.0, min(200.0, self.text_item.font_size + delta * 2))
            self.font_size = self.text_item.font_size
        else:
            self.pen_width = max(1.0, min(40.0, self.pen_width + delta))
            self._update_cursor()
        self.update()

    def _enter_draw(self) -> None:
        if self.mode == "draw":
            return
        self.mode = "draw"
        self._anim_timer.stop()
        self.zoom = self.zoom_target
        self._bg_cache = None
        self._update_cursor()
        self.update()

    # ===================================================================== #
    # Texto
    # ===================================================================== #
    def _start_text(self, pos: QPointF) -> None:
        self._commit_text()
        self.text_item = Item("text", self._color(), self.pen_width,
                              [self._text_origin(pos, self.font_size)],
                              font_size=self.font_size, font_family=self.cfg.font_family,
                              neutral=PALETTE[self.color_key][1] is None)
        self._caret_on = True
        self._caret.start()
        self._update_cursor()
        self.update()

    def _text_origin(self, pos: QPointF, size: float) -> QPointF:
        """Esquina del texto para que el cursor quede a media altura de la primera línea."""
        fm = QFontMetricsF(make_font(self.cfg.font_family, size))
        return QPointF(pos.x(), pos.y() - fm.ascent() * 0.62)

    def _commit_text(self) -> None:
        if self.text_item is None:
            return
        it, self.text_item = self.text_item, None
        self._caret.stop()
        if it.text.strip():
            self._add_item(it)
        self._update_cursor()
        self.update()

    def _text_key(self, e: QKeyEvent) -> bool:
        it = self.text_item
        key, mods = e.key(), e.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        if key == Qt.Key.Key_Escape:
            self._commit_text()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            it.text += "\n"
        elif key == Qt.Key.Key_Backspace:
            it.text = it.text[:-1]
        elif ctrl and key == Qt.Key.Key_V:
            it.text += QGuiApplication.clipboard().text()
        elif ctrl and key == Qt.Key.Key_Z and not mods & Qt.KeyboardModifier.ShiftModifier:
            self.text_item = None
            self._caret.stop()
            self._update_cursor()
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self._change_width(1 if key == Qt.Key.Key_Up else -1)
        elif e.text() and e.text().isprintable() and not ctrl:
            it.text += e.text()
        else:
            return False
        self._caret_on = True
        self.update()
        return True

    # ===================================================================== #
    # Dibujo
    # ===================================================================== #
    def _push_history(self, before: list[Item]) -> None:
        """Guarda la foto de antes de un cambio. Un cambio nuevo borra lo que se podía rehacer."""
        self.history.append(before)
        self.future.clear()

    def _add_item(self, item: Item) -> None:
        self._push_history(list(self.items))
        layer = self._layer_pixmap()  # crea la capa si no existe (sin el item nuevo)
        self.items.append(item)
        src = None
        if item.blur:
            src = self._blur_src or blurred(self._composite(layer))
            self._blur_src = None
        with _painter(layer) as p:
            _safe_paint(p, item, self.cfg.shadow, src)

    def _add_vertex(self) -> None:
        """Alt mientras arrastras una flecha o línea: fija un vértice donde está el
        mouse y lo que sigue sale curvo, pasando suave por ese punto."""
        it = self.current
        if it is None or it.kind not in ("arrow", "line"):
            return
        tip = it.points[-1]
        if (tip - it.points[-2]).manhattanLength() < 6:
            return  # el mouse no se ha movido desde el último vértice
        it.points.insert(-1, QPointF(tip))
        self.update()

    def nativeEvent(self, event_type, message):
        # Soltar Alt solo hace que Windows active el "menú" invisible de la ventana
        # y se coma la siguiente tecla. Como Alt aquí agrega vértices, se bloquea.
        try:
            from ctypes import wintypes
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0112 and (msg.wParam & 0xFFF0) == 0xF100:  # WM_SYSCOMMAND, SC_KEYMENU
                return True, 0
        except Exception:
            pass
        return super().nativeEvent(event_type, message)

    def _maybe_snap(self, pt: QPointF, kind: str) -> QPointF:
        if self.board and self.cfg.snap_to_grid and kind in ("line", "rect", "ellipse", "arrow"):
            return snap(pt, self.cfg.grid_spacing)
        return pt

    def mousePressEvent(self, e) -> None:
        if self.closing:
            return
        if e.button() == Qt.MouseButton.RightButton:
            self.request_close()
            return
        if e.button() != Qt.MouseButton.LeftButton:
            return
        pos = e.position()
        self._entry_click = self.mode == "zoom"
        if self.mode == "zoom":
            self.anchor = QPointF(pos)
            self._enter_draw()
        if self.text_item is not None:
            self._start_text(pos)
            return
        if self.eraser is not None:
            self._erase_before = list(self.items)
            self._erase_last = QPointF(pos)
            self._erase(pos, pos)
            return
        mods = e.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        if ctrl and shift:
            kind = "arrow"
        elif ctrl:
            kind = "rect"
        elif shift:
            kind = "line"
        elif self.tab_down:
            kind = "ellipse"
        else:
            kind = "pen"
        if self.blur_mode and kind == "arrow":
            kind = "rect"  # una flecha difuminada no tiene sentido: Ctrl+Shift también es rectángulo
        start = self._maybe_snap(pos, kind)
        self.current = Item(kind, self._color(), self.pen_width, [start, QPointF(start)]
                            if kind != "pen" else [start],
                            highlight=self._highlight and kind == "pen")
        self.current.neutral = PALETTE[self.color_key][1] is None
        if self.blur_mode:
            self.current.blur = True
            self.current.highlight = False
            self.current.width = self._blur_width()
            # Se difumina una sola vez lo que se ve ahora; al arrastrar solo se recorta.
            self._blur_src = blurred(self._composite(self._layer_pixmap() if self.items else None))
        self.update()

    def mouseMoveEvent(self, e) -> None:
        pos = e.position()
        if self.mode == "zoom" and not self.closing:
            self.anchor = QPointF(pos)
            self._bg_cache = None
            self.update()
            return
        if self._erase_last is not None:
            self._erase(self._erase_last, pos)
            self._erase_last = QPointF(pos)
            return
        if self.text_item is not None and not self.text_item.text:
            # Como en ZoomIt: mientras no escribas nada, el texto sigue al mouse.
            self.text_item.points[0] = self._text_origin(pos, self.text_item.font_size)
            self.update()
            return
        if self.current is None:
            return
        if self.current.kind == "pen":
            last = self.current.points[-1]
            if (pos - last).manhattanLength() >= 1.2:
                self.current.points.append(QPointF(pos))
        else:
            self.current.points[-1] = self._maybe_snap(pos, self.current.kind)
        self.update()

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self._erase_last is not None:
            # Toda la pasada del borrador es un solo paso de Ctrl+Z.
            if self._erase_before is not None and self._erase_before != self.items:
                self._push_history(self._erase_before)
            self._erase_before = self._erase_last = None
            return
        if e.button() != Qt.MouseButton.LeftButton or self.current is None:
            return
        item, self.current = self.current, None
        if self._entry_click and item.kind == "pen" and len(item.points) < 3:
            self.update()  # el clic que fija el zoom no deja un punto
            return
        if item.kind == "pen" or (item.points[0] - item.points[-1]).manhattanLength() > 2:
            self._add_item(item)
        self._blur_src = None
        self.update()

    def wheelEvent(self, e) -> None:
        steps = e.angleDelta().y() / 120
        if not steps:
            return
        if self.mode == "zoom":
            self._set_zoom_target(self.zoom_target * (ZOOM_STEP ** steps))
        else:
            self._change_width(steps)

    # ===================================================================== #
    # Teclado
    # ===================================================================== #
    def event(self, e) -> bool:
        # Tab se usa para la elipse: hay que atraparla antes de que Qt la use
        # para mover el foco.
        if e.type() == e.Type.KeyPress and e.key() == Qt.Key.Key_Tab:
            self.tab_down = True
            return True
        if e.type() == e.Type.KeyRelease and e.key() == Qt.Key.Key_Tab:
            self.tab_down = False
            return True
        return super().event(e)

    def keyPressEvent(self, e: QKeyEvent) -> None:
        if self.closing:
            return
        if self.text_item is not None and self._text_key(e):
            return
        key, mods = e.key(), e.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        letter = chr(key) if Qt.Key.Key_A <= key <= Qt.Key.Key_Z else ""

        if key == Qt.Key.Key_Alt:
            if not e.isAutoRepeat():
                self._add_vertex()
        elif key == Qt.Key.Key_Escape:
            self.escape()
        elif self.mode == "zoom" and key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self._set_zoom_target(self.zoom_target * (ZOOM_STEP if key == Qt.Key.Key_Up else 1 / ZOOM_STEP))
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self._change_width(1 if key == Qt.Key.Key_Up else -1)
        elif ctrl and (letter == "Y" or (letter == "Z" and shift)):
            self._redo()
        elif ctrl and letter == "Z":
            self._undo()
        elif ctrl and letter == "C":
            self._copy()
        elif ctrl and letter == "S":
            self._save()
        elif ctrl:
            return
        elif letter == "B":
            self._enter_draw()
            want = "segment" if shift else "stroke"
            self.blur_mode = False
            self._set_eraser(None if self.eraser == want else want)
        elif letter == "X":
            self._enter_draw()
            self._set_blur(not self.blur_mode)
        elif letter in PALETTE:
            self._enter_draw()
            self.eraser = None
            self.blur_mode = False
            self.color_key = letter
            self._highlight = shift
            self._update_cursor()
            self.toast.emit(f"{PALETTE[letter][0]}{' (resaltador)' if shift else ''}")
        elif letter == "K" or letter == "W":
            self._enter_draw()
            want = "dark" if letter == "K" else "light"
            self.board = None if self.board == want else want
            self._bg_cache = None
            if any(it.blur for it in self.items):
                self._layer = None  # el difuminado depende del fondo: se recalcula
            self._recolor_neutral()
            self._update_cursor()
            self.update()
        elif letter == "E":
            if self.items:
                self._push_history(list(self.items))
            self.items = []
            self._layer = None
            self.update()
        elif letter == "T":
            self._enter_draw()
            self.eraser = None
            self.blur_mode = False
            self._start_text(QPointF(self.mapFromGlobal(QCursor.pos())))
        else:
            super().keyPressEvent(e)

    def _recolor_neutral(self) -> None:
        """La tinta neutra sigue al fondo: blanca en oscuro, grafito en la pizarra clara."""
        color = QColor(NEUTRAL_ON_LIGHT if self.board == "light" else NEUTRAL_ON_DARK)
        changed = False
        for it in self.items + [x for x in (self.text_item,) if x is not None]:
            if it.neutral:
                it.color = color
                changed = True
        if changed:
            self._layer = None

    def _undo(self) -> None:
        if self.history:
            self.future.append(list(self.items))
            self.items = self.history.pop()
            self._layer = None
            self.update()

    def _redo(self) -> None:
        if self.future:
            self.history.append(list(self.items))
            self.items = self.future.pop()
            self._layer = None
            self.update()

    # ===================================================================== #
    # Copiar / guardar lo que se ve
    # ===================================================================== #
    def _snapshot(self) -> QPixmap:
        caret, self._caret_on = self._caret_on, False
        pm = self.grab()
        self._caret_on = caret
        return pm

    def _copy(self) -> None:
        QGuiApplication.clipboard().setPixmap(self._snapshot())
        self.toast.emit("Copiado al portapapeles")

    def _save(self) -> None:
        folder = self.cfg.screenshots_path
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"pizarra-{datetime.now():%Y%m%d-%H%M%S}.png"
        self._snapshot().save(str(path), "PNG")
        self.toast.emit(f"Guardado: {path.name}")


@contextmanager
def _painter(device):
    """QPainter que siempre se cierra, aunque haya una excepción a medio pintar.
    Un pintor abierto sobre un pixmap que se destruye tumba el proceso."""
    p = QPainter(device)
    try:
        yield p
    finally:
        if p.isActive():
            p.end()


def _safe_paint(p: QPainter, item: Item, shadow: bool, blur_src: QPixmap | None = None) -> None:
    """Pinta un trazo; si ese trazo falla, se salta (y queda en el log) sin
    romper el resto del dibujo."""
    p.save()
    try:
        paint_item(p, item, shadow, blur_src)
    except Exception:
        traceback.print_exc()
    finally:
        p.restore()


def _is_foreground(hwnd: int) -> bool:
    try:
        return int(ctypes.windll.user32.GetForegroundWindow() or 0) == hwnd
    except Exception:
        return True


def _force_foreground(hwnd: int) -> bool:
    """Pone la ventana al frente con foco de teclado. Devuelve si lo logró.

    `SetForegroundWindow` solo funciona si este proceso recibió la última
    tecla. Con un atajo rápido (o mandado por SendInput, como Puente F1) la
    tecla soltada llega a la app de enfrente antes de que la ventana se
    muestre, y Windows niega el foco: la pizarra se ve, pero `Esc` y las
    teclas le llegan a la otra app. En ese caso se une un momento la cola de
    entrada con la de la ventana de enfrente, que sí puede ceder el foco.
    """
    try:
        user32 = ctypes.windll.user32
        if user32.SetForegroundWindow(hwnd) and _is_foreground(hwnd):
            user32.SetFocus(hwnd)
            return True
        fg = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        my_tid = ctypes.windll.kernel32.GetCurrentThreadId()
        attached = bool(fg_tid and fg_tid != my_tid and user32.AttachThreadInput(my_tid, fg_tid, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            user32.SetActiveWindow(hwnd)
            user32.SetFocus(hwnd)
        finally:
            if attached:
                user32.AttachThreadInput(my_tid, fg_tid, False)
        return _is_foreground(hwnd)
    except Exception:
        return False
