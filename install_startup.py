# -*- coding: utf-8 -*-
"""
install_startup.py — Crea un acceso directo en la carpeta de Inicio de Windows
para que Pizarra Zoom arranque sola (en segundo plano, sin consola) al iniciar sesión.

Uso:  python install_startup.py           (instala)
      python install_startup.py --remove  (desinstala)
También se activa o desactiva desde el ícono de la bandeja: "Arrancar con Windows".
"""
import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(PROJECT_DIR, "pizarra_zoom.py")
SHORTCUT_NAME = "Pizarra Zoom.lnk"


def _pythonw():
    # Preferir el pythonw.exe del venv del proyecto aunque esto se ejecute con otro Python.
    venv = os.path.join(PROJECT_DIR, "venv", "Scripts", "pythonw.exe")
    if os.path.exists(venv):
        return venv
    # dirname(sys.executable): dentro de un venv, pythonw.exe vive en <venv>\Scripts\.
    return os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "pythonw.exe")


def shortcut_path():
    import winshell
    return os.path.join(winshell.startup(), SHORTCUT_NAME)


def is_installed():
    return os.path.exists(shortcut_path())


def install():
    from win32com.client import Dispatch
    path = shortcut_path()
    shortcut = Dispatch("WScript.Shell").CreateShortCut(path)
    shortcut.TargetPath = _pythonw()
    shortcut.Arguments = f'"{SCRIPT}"'
    shortcut.WorkingDirectory = PROJECT_DIR
    shortcut.IconLocation = _pythonw()
    shortcut.Description = "Pizarra Zoom (Alt+1 zoom, Alt+2 dibujar, Alt+5 zoom en vivo)"
    shortcut.save()
    print(f"Acceso directo creado: {path}")
    print("Pizarra Zoom arrancará sola en el próximo inicio de sesión.")


def remove():
    path = shortcut_path()
    if os.path.exists(path):
        os.remove(path)
        print(f"Eliminado: {path}")
    else:
        print("No había ningún acceso directo instalado.")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else install()
