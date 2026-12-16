# -*- coding: utf-8 -*-
"""Arranque: aplicación Qt, ícono en la bandeja y atajos globales."""
from __future__ import annotations

import ctypes
import os
import sys

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QAction, QCursor, QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import __version__
from .config import PROJECT_DIR, load_config
from .hotkeys import HotkeyManager, pretty
from .icon import make_icon
from .livezoom import LiveZoom
from .overlay import Overlay

MUTEX_NAME = "PizarraZoom.SingleInstance"


def _already_running() -> bool:
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


class PizarraApp:
    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.cfg = load_config()
        self.overlay = Overlay(self.cfg, remember=True)
        self.overlay.toast.connect(self._toast)
        self.overlay.opened.connect(self._overlay_opened)
        self.overlay.closed.connect(self._overlay_closed)
        self.live = LiveZoom(self.cfg.live_zoom_level, self.cfg.animate)
        self.live.started.connect(self._live_started)
        self.live.stopped.connect(self._live_stopped)

        self.hotkeys = HotkeyManager()
        self.hotkeys.triggered.connect(self.on_hotkey)

        self.tray = QSystemTrayIcon(make_icon())
        self.tray.setToolTip(f"Pizarra Zoom {__version__}")
        self.tray.setContextMenu(self._build_menu())
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

        failed = []
        for name, combo in (("zoom", self.cfg.hotkey_zoom), ("draw", self.cfg.hotkey_draw),
                            ("live", self.cfg.hotkey_live)):
            try:
                ok = self.hotkeys.register(name, combo)
            except ValueError as exc:
                print(f"[atajos] {exc}")
                ok = False
            if not ok:
                failed.append(pretty(combo))
        if failed:
            msg = (f"No pude tomar {', '.join(failed)}: otra app ya los usa "
                   "(¿ZoomIt sigue abierto?). Ciérrala y vuelve a abrir Pizarra Zoom, "
                   "o cambia los atajos en el archivo .env.")
            print("[atajos] " + msg)
            QTimer.singleShot(800, lambda: self.tray.showMessage(
                "Pizarra Zoom", msg, QSystemTrayIcon.MessageIcon.Warning, 8000))
        else:
            print(f"[atajos] Listo: zoom {pretty(self.cfg.hotkey_zoom)}, dibujar "
                  f"{pretty(self.cfg.hotkey_draw)}, zoom en vivo {pretty(self.cfg.hotkey_live)}")

    # ------------------------------------------------------------------ #
    def on_hotkey(self, name: str) -> None:
        if name == "zoom":
            self._toggle_overlay("zoom")
        elif name == "draw":
            if self.overlay.isVisible() and self.overlay.mode == "zoom":
                self.overlay._enter_draw()  # como ZoomIt: Alt+2 dentro del zoom fija y dibuja
            else:
                self._toggle_overlay("draw")
        elif name == "live":
            if self.overlay.isVisible():
                self.overlay.request_close()
            self.live.toggle()
        elif name == "overlay_esc":
            self.overlay.escape()
        elif name == "live_exit":
            self.live.stop()
        elif name == "live_in":
            self.live.zoom_in()
        elif name == "live_out":
            self.live.zoom_out()

    def _toggle_overlay(self, mode: str) -> None:
        if self.overlay.isVisible():
            self.overlay.request_close()
            return
        if self.live.active:
            self.live.stop(immediate=True)
        pos = QCursor.pos()
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        shot = screen.grabWindow(0)
        local = QPointF(pos - screen.geometry().topLeft())
        self.overlay.open(screen, shot, mode, local)

    # Mientras la pizarra está abierta, Esc también es un atajo global: así cierra
    # aunque Windows no le haya dado el foco del teclado a la ventana.
    def _overlay_opened(self) -> None:
        if not self.live.active:
            self.hotkeys.register("overlay_esc", "esc")

    def _overlay_closed(self) -> None:
        self.hotkeys.unregister("overlay_esc")

    def _live_started(self) -> None:
        self.hotkeys.unregister("overlay_esc")  # el Esc pasa al zoom en vivo
        self.hotkeys.register("live_exit", "esc")
        self.hotkeys.register("live_in", "ctrl+up")
        self.hotkeys.register("live_out", "ctrl+down")

    def _live_stopped(self) -> None:
        for name in ("live_exit", "live_in", "live_out"):
            self.hotkeys.unregister(name)

    # ------------------------------------------------------------------ #
    def _build_menu(self) -> QMenu:
        menu = QMenu()
        for label, name in ((f"Zoom\t{pretty(self.cfg.hotkey_zoom)}", "zoom"),
                            (f"Dibujar\t{pretty(self.cfg.hotkey_draw)}", "draw"),
                            (f"Zoom en vivo\t{pretty(self.cfg.hotkey_live)}", "live")):
            act = QAction(label, menu)
            # Pequeña espera para que el menú se cierre antes de capturar la pantalla.
            act.triggered.connect(lambda _=False, n=name: QTimer.singleShot(250, lambda: self.on_hotkey(n)))
            menu.addAction(act)
        menu.addSeparator()
        self.startup_action = QAction("Arrancar con Windows", menu, checkable=True)
        self.startup_action.setChecked(_startup_installed())
        self.startup_action.toggled.connect(_set_startup)
        menu.addAction(self.startup_action)
        folder = QAction("Abrir carpeta de capturas", menu)
        folder.triggered.connect(self._open_shots)
        menu.addAction(folder)
        cfg = QAction("Editar configuración (.env)", menu)
        cfg.triggered.connect(self._open_env)
        menu.addAction(cfg)
        menu.addSeparator()
        quit_act = QAction("Salir", menu)
        quit_act.triggered.connect(self.quit)
        menu.addAction(quit_act)
        return menu

    def _tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.tray.showMessage(
                "Pizarra Zoom",
                f"{pretty(self.cfg.hotkey_zoom)} zoom · {pretty(self.cfg.hotkey_draw)} dibujar · "
                f"{pretty(self.cfg.hotkey_live)} zoom en vivo",
                QSystemTrayIcon.MessageIcon.NoIcon, 3000)

    def _toast(self, text: str) -> None:
        print(f"[pizarra] {text}")

    def _open_shots(self) -> None:
        folder = self.cfg.screenshots_path
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)

    def _open_env(self) -> None:
        env = PROJECT_DIR / ".env"
        if not env.exists():
            example = PROJECT_DIR / ".env.example"
            env.write_text(example.read_text(encoding="utf-8") if example.exists() else "", encoding="utf-8")
        os.startfile(env)

    def quit(self) -> None:
        self.live.stop(immediate=True)
        self.hotkeys.shutdown()
        self.tray.hide()
        self.app.quit()


def _startup_installed() -> bool:
    try:
        import install_startup
        return install_startup.is_installed()
    except Exception:
        return False


def _set_startup(on: bool) -> None:
    try:
        import install_startup
        install_startup.install() if on else install_startup.remove()
    except Exception as exc:
        print(f"[arranque] No se pudo cambiar el arranque automático: {exc}")


def main() -> int:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Pizarra Zoom")
    if _already_running():
        print("Pizarra Zoom ya está abierta (mira el ícono en la bandeja).")
        return 0
    sys.path.insert(0, str(PROJECT_DIR))
    pizarra = PizarraApp(app)  # noqa: F841  (mantener la referencia viva)
    return app.exec()
