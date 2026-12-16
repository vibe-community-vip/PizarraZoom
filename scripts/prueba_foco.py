# -*- coding: utf-8 -*-
"""Prueba del foco y de Esc con atajos sintéticos (SendInput), como Puente F1.

OJO: muestra la pizarra a pantalla completa unos segundos y manda teclas.
Úsala sin tocar la PC. Usa un atajo de prueba (Ctrl+Alt+Shift+F9) para no
chocar con la Pizarra Zoom que ya esté abierta.

    .\\venv\\Scripts\\python.exe scripts\\prueba_foco.py

Termina en TODO BIEN si:
  1. la pizarra abre con el foco del teclado aunque el atajo llegue de golpe
     (Alt y la tecla ya soltados cuando la ventana aparece);
  2. Esc la cierra a la primera;
  3. Esc la cierra aunque otra ventana le haya robado el foco;
  4. con un texto a medio escribir, el primer Esc lo termina y el segundo cierra.
"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ctypes.windll.shcore.SetProcessDpiAwareness(2)

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from pizarra.app import PizarraApp  # noqa: E402
from pizarra.config import load_config  # noqa: E402
from pizarra.hotkeys import HotkeyManager  # noqa: E402
from pizarra.livezoom import LiveZoom  # noqa: E402
from pizarra.overlay import Overlay, _force_foreground, _is_foreground  # noqa: E402

user32 = ctypes.WinDLL("user32", use_last_error=True)

KEYEVENTF_KEYUP = 0x2
VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "f9": 0x78, "esc": 0x1B, "t": 0x54}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def send_combo(*keys: str) -> None:
    """Todo el atajo en una sola llamada, igual que Puente F1."""
    seq = [(k, 0) for k in keys] + [(k, KEYEVENTF_KEYUP) for k in reversed(keys)]
    arr = (INPUT * len(seq))()
    for i, (k, fl) in enumerate(seq):
        arr[i].type = 1
        arr[i].u.ki = KEYBDINPUT(VK[k], 0, fl, 0, 0)
    user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds() -> float:
    li = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO))
    user32.GetLastInputInfo(ctypes.byref(li))
    return (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000.0


if "--ya" not in sys.argv:
    # Espera a que nadie esté usando la PC (20 s sin teclado ni mouse), hasta 10 min.
    print("Esperando 20 s sin teclado ni mouse para empezar...", flush=True)
    t0 = time.monotonic()
    while idle_seconds() < 20:
        if time.monotonic() - t0 > 600:
            print("No hubo 20 s libres en 10 minutos; no corrí la prueba.")
            sys.exit(2)
        time.sleep(1)

app = QApplication(sys.argv)
fails: list[str] = []


def check(ok: bool, label: str) -> None:
    print(("ok    " if ok else "FALLA ") + label)
    if not ok:
        fails.append(label)


def wait(ms: int) -> None:
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.005)


def wait_until(cond, ms: int) -> bool:
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.005)
    return cond()


# Una ventana de OTRA app (otro proceso) que tiene el foco al empezar: así
# Windows aplica de verdad su regla de "solo el que recibió la última tecla".
OTHER_APP = r'''
import ctypes, sys
from PySide6.QtWidgets import QApplication, QLabel
sys.path.insert(0, sys.argv[1])
from pizarra.overlay import _force_foreground
app = QApplication([])
w = QLabel("  prueba de foco: otra app  ")
w.setGeometry(60, 60, 300, 100)
w.show()
app.processEvents()
_force_foreground(int(w.winId()))
print(int(w.winId()), flush=True)
app.exec()
'''
import subprocess  # noqa: E402

proc = subprocess.Popen([sys.executable, "-c", OTHER_APP, str(Path(__file__).resolve().parent.parent)],
                        stdout=subprocess.PIPE, text=True)
OTHER = int(proc.stdout.readline())
wait(300)


class _Other:
    def winId(self) -> int:
        return OTHER

    def close(self) -> None:
        proc.terminate()


other = _Other()
print(f"info  la otra app tiene el foco: {_is_foreground(OTHER)}")

# --- 0. Reproducir: la forma vieja (solo SetForegroundWindow) falla cuando este
#        proceso no recibió la última tecla. --------------------------------------
probe = QWidget(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
probe.setGeometry(320, 40, 120, 60)
probe.show()
wait(100)
send_combo("shift")  # la última tecla la recibe la otra ventana
wait(100)
user32.SetForegroundWindow(int(probe.winId()))
wait(100)
old_ok = _is_foreground(int(probe.winId()))
print(f"info  forma vieja (solo SetForegroundWindow): {'consiguió' if old_ok else 'NO consiguió'} el foco")
probe.hide()
_force_foreground(int(other.winId()))
wait(150)

# --- Mismo enrutado que la app real, con un atajo de prueba ------------------------
cfg = load_config()
pz = PizarraApp.__new__(PizarraApp)
pz.app, pz.cfg = app, cfg
pz.overlay = Overlay(cfg)
pz.overlay.opened.connect(pz._overlay_opened)
pz.overlay.closed.connect(pz._overlay_closed)
pz.live = LiveZoom(cfg.live_zoom_level, cfg.animate)
pz.live.started.connect(pz._live_started)
pz.live.stopped.connect(pz._live_stopped)
pz.hotkeys = HotkeyManager()
pz.hotkeys.triggered.connect(pz.on_hotkey)
check(pz.hotkeys.register("draw", "ctrl+alt+shift+f9"), "registrar el atajo de prueba")
ov = pz.overlay


def hwnd() -> int:
    return int(ov.winId())


def open_by_hotkey(label: str) -> None:
    send_combo("ctrl", "alt", "shift", "f9")
    check(wait_until(ov.isVisible, 1500), f"{label}: la pizarra se abre con el atajo sintético")
    wait(400)
    check(_is_foreground(hwnd()), f"{label}: la pizarra tiene el foco del teclado")


def closes_with_esc(label: str) -> None:
    send_combo("esc")
    check(wait_until(lambda: not ov.isVisible(), 1500), f"{label}: Esc la cierra a la primera")
    wait(250)


# 1-2. Atajo de golpe + Esc
open_by_hotkey("1")
closes_with_esc("2")

# 3. Otra ventana le roba el foco; Esc igual cierra
open_by_hotkey("3")
_force_foreground(int(other.winId()))
wait(100)
print(f"info  foco robado por otra ventana: {_is_foreground(int(other.winId()))}")
closes_with_esc("3 (sin foco)")

# 4. Texto a medio escribir: primer Esc lo termina, segundo cierra
open_by_hotkey("4")
send_combo("t")
wait(150)
ov.text_item and setattr(ov.text_item, "text", "hola")
send_combo("esc")
wait(300)
check(ov.isVisible() and ov.text_item is None and len(ov.items) == 1,
      "4: el primer Esc termina el texto sin cerrar")
closes_with_esc("4")

# Esc ya no está tomado cuando la pizarra está cerrada
pz.hotkeys.unregister("draw")
wait(100)
probe_hk = HotkeyManager()
check(probe_hk.register("libre", "esc"), "al cerrar, Esc queda libre para las demás apps")
probe_hk.shutdown()
pz.hotkeys.shutdown()
other.close()

print()
print("TODO BIEN" if not fails else f"FALLARON {len(fails)}: {fails}")
sys.exit(1 if fails else 0)
