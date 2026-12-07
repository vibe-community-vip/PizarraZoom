# -*- coding: utf-8 -*-
"""Zoom en vivo (Alt+5): la pantalla sigue moviéndose mientras está ampliada.

Usa la API de Lupa de Windows (Magnification.dll, `MagSetFullscreenTransform`),
la misma base que la Lupa del sistema. No hay captura: Windows amplía el
escritorio real, así que los videos, el cursor y las ventanas siguen vivos.

El encuadre se calcula para que el punto bajo el cursor sea el punto real bajo
el cursor; por eso los clics caen donde se ven, sin transformar la entrada.

Mientras está activo se registran atajos temporales:
  Esc = salir · Ctrl+Arriba / Ctrl+Abajo = más o menos zoom.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes

from PySide6.QtCore import QObject, QTimer, Signal

user32 = ctypes.windll.user32


class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]


user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFO)]

try:
    _mag = ctypes.WinDLL("Magnification")
    _mag.MagInitialize.restype = wintypes.BOOL
    _mag.MagUninitialize.restype = wintypes.BOOL
    _mag.MagSetFullscreenTransform.argtypes = [ctypes.c_float, ctypes.c_int, ctypes.c_int]
    _mag.MagSetFullscreenTransform.restype = wintypes.BOOL
except OSError:  # pragma: no cover - Windows sin la DLL (ediciones N muy recortadas)
    _mag = None

STEP = 1.25


class LiveZoom(QObject):
    started = Signal()
    stopped = Signal()

    def __init__(self, level: float, animate: bool = True) -> None:
        super().__init__()
        self.level = level
        self.animate = animate
        self.active = False
        self._z = 1.0
        self._target = 1.0
        self._leaving = False
        self._timer = QTimer(self)
        self._timer.setInterval(10)
        self._timer.timeout.connect(self._tick)

    @property
    def available(self) -> bool:
        return _mag is not None

    def toggle(self) -> None:
        if self.active and not self._leaving:
            self.stop()
        else:
            self.start()

    def start(self) -> bool:
        if _mag is None:
            return False
        if not self.active:
            if not _mag.MagInitialize():
                return False
            self.active = True
            self._z = 1.0
            self.started.emit()
        self._leaving = False
        self._target = self.level
        if not self.animate:
            self._z = self._target
        self._timer.start()
        return True

    def stop(self, immediate: bool = False) -> None:
        if not self.active:
            return
        self._leaving = True
        self._target = 1.0
        if immediate or not self.animate:
            self._finish()

    def zoom_in(self) -> None:
        if self.active and not self._leaving:
            self.level = min(16.0, self.level * STEP)
            self._target = self.level

    def zoom_out(self) -> None:
        if self.active and not self._leaving:
            self.level = max(1.25, self.level / STEP)
            self._target = self.level

    def _finish(self) -> None:
        self._timer.stop()
        _mag.MagSetFullscreenTransform(1.0, 0, 0)
        _mag.MagUninitialize()
        self.active = False
        self._leaving = False
        self._z = 1.0
        self.stopped.emit()

    def _tick(self) -> None:
        # Acercamiento suave al nivel pedido (también hace la animación de
        # entrada y de salida).
        self._z += (self._target - self._z) * 0.22
        if abs(self._target - self._z) < 0.005:
            self._z = self._target
        if self._leaving and self._z <= 1.001:
            self._finish()
            return
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        # La transformación es de todo el escritorio: el píxel s de la pantalla
        # muestra el punto (offset + s / zoom). Con offset = cursor * (1 - 1/zoom)
        # el punto bajo el cursor es el real, y el monitor donde está el mouse
        # nunca muestra nada fuera de sí mismo (medido con dos monitores).
        k = 1 - 1 / self._z
        x = pt.x * k
        y = pt.y * k
        _mag.MagSetFullscreenTransform(ctypes.c_float(self._z), int(round(x)), int(round(y)))
