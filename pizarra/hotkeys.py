# -*- coding: utf-8 -*-
"""Atajos globales con RegisterHotKey de Windows.

Por qué RegisterHotKey y no la librería `keyboard` (la que usa WhisperFlow):
- Es el mismo mecanismo que usa ZoomIt: Windows avisa al instante, sin un hook de
  teclado de bajo nivel que procese cada tecla que tecleas en todo el sistema.
- Si otra app ya tiene el atajo (por ejemplo ZoomIt abierto), Windows lo dice y
  podemos avisar en la bandeja, en lugar de que los dos se peleen en silencio.

Los atajos se registran en un hilo propio con su bucle de mensajes; cada
pulsación se reenvía al hilo de Qt con una señal.
"""
from __future__ import annotations

import ctypes
import queue
import threading
from ctypes import wintypes

from PySide6.QtCore import QObject, Signal

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WM_HOTKEY = 0x0312
WM_APP = 0x8000
WM_QUIT = 0x0012
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000

_MODS = {"alt": MOD_ALT, "ctrl": MOD_CONTROL, "control": MOD_CONTROL,
         "shift": MOD_SHIFT, "win": MOD_WIN}
_VKS = {
    "esc": 0x1B, "escape": 0x1B, "space": 0x20, "enter": 0x0D, "tab": 0x09,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "pageup": 0x21, "pagedown": 0x22, "home": 0x24, "end": 0x23,
    "plus": 0xBB, "minus": 0xBD,
}
_VKS.update({f"f{i}": 0x70 + i - 1 for i in range(1, 25)})

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def parse_hotkey(text: str) -> tuple[int, int]:
    """'alt+1' -> (MOD_ALT, VK_1). Lanza ValueError si no se entiende."""
    mods, vk = MOD_NOREPEAT, None
    for part in (p.strip().lower() for p in text.split("+") if p.strip()):
        if part in _MODS:
            mods |= _MODS[part]
        elif part in _VKS:
            vk = _VKS[part]
        elif len(part) == 1 and part.isalnum():
            vk = ord(part.upper())
        else:
            raise ValueError(f"tecla desconocida: {part!r}")
    if vk is None:
        raise ValueError(f"al atajo {text!r} le falta una tecla")
    return mods, vk


def pretty(text: str) -> str:
    return "+".join(p.strip().capitalize() for p in text.split("+"))


class HotkeyManager(QObject):
    triggered = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._cmds: queue.Queue = queue.Queue()
        self._ready = threading.Event()
        self._thread_id = 0
        self._next_id = 1
        self._by_name: dict[str, int] = {}
        self._by_id: dict[int, str] = {}
        threading.Thread(target=self._run, name="hotkeys", daemon=True).start()
        self._ready.wait(2)

    # -- API (desde el hilo de Qt) ------------------------------------------ #
    def register(self, name: str, combo: str) -> bool:
        """Registra el atajo y devuelve si Windows lo aceptó (bloquea ~1 ms)."""
        mods, vk = parse_hotkey(combo)
        done = threading.Event()
        result = {}
        self._post(("reg", name, mods, vk, done, result))
        done.wait(2)
        return bool(result.get("ok"))

    def unregister(self, name: str) -> None:
        self._post(("unreg", name, 0, 0, None, None))

    def shutdown(self) -> None:
        user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    # -- hilo de mensajes ---------------------------------------------------- #
    def _post(self, cmd) -> None:
        self._cmds.put(cmd)
        user32.PostThreadMessageW(self._thread_id, WM_APP, 0, 0)

    def _run(self) -> None:
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # crea la cola de mensajes
        self._thread_id = kernel32.GetCurrentThreadId()
        self._ready.set()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                name = self._by_id.get(int(msg.wParam))
                if name:
                    self.triggered.emit(name)
            elif msg.message == WM_APP:
                self._drain()
        for hk_id in list(self._by_id):
            user32.UnregisterHotKey(None, hk_id)

    def _drain(self) -> None:
        while not self._cmds.empty():
            op, name, mods, vk, done, result = self._cmds.get()
            old = self._by_name.pop(name, None)
            if old is not None:
                user32.UnregisterHotKey(None, old)
                self._by_id.pop(old, None)
            if op == "reg":
                hk_id = self._next_id
                self._next_id += 1
                ok = bool(user32.RegisterHotKey(None, hk_id, mods, vk))
                if ok:
                    self._by_name[name] = hk_id
                    self._by_id[hk_id] = name
                result["ok"] = ok
            if done is not None:
                done.set()
