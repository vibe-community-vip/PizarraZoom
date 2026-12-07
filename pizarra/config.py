# -*- coding: utf-8 -*-
"""Configuración: paleta, pizarras y lectura del archivo .env.

Todo lo que alguien querría ajustar a su gusto vive aquí o en el `.env`
(ver `.env.example`). Las variables del sistema tienen prioridad sobre el `.env`.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------- #
# Paleta (estilo Miro: colores suaves, nada de rojo puro)
# Tecla -> (nombre, color). Shift + tecla = resaltador del mismo color.
# B no es un color: es el borrador (B línea completa, Shift+B goma).
# --------------------------------------------------------------------------- #
PALETTE = {
    "R": ("coral", "#FF6B6B"),
    "O": ("ámbar", "#FFB547"),
    "Y": ("ámbar", "#FFB547"),
    "G": ("menta", "#34D8A0"),
    "A": ("azul", "#4D9DFF"),   # en ZoomIt el azul es B; aquí B es el borrador
    "P": ("violeta", "#A47CFF"),
    "N": ("neutro", None),  # blanco sobre fondos oscuros, grafito sobre la pizarra clara
}
NEUTRAL_ON_DARK = "#F5F5F7"
NEUTRAL_ON_LIGHT = "#2B2D33"

# --------------------------------------------------------------------------- #
# Pizarras: K = oscura, W = clara. Ninguna es negro o blanco puro.
# --------------------------------------------------------------------------- #
BOARDS = {
    "dark": {"bg": "#1E2027", "dot": (255, 255, 255, 40)},
    "light": {"bg": "#F3F3F6", "dot": (40, 44, 60, 40)},
}


def _load_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        values[key.strip()] = value
    return values


@dataclass
class Config:
    hotkey_zoom: str = "alt+1"
    hotkey_draw: str = "alt+2"
    hotkey_live: str = "alt+5"
    zoom_level: float = 2.0          # nivel inicial de Alt+1 (ZoomIt: slider 3 = 2x)
    live_zoom_level: float = 2.0     # nivel inicial de Alt+5
    pen_width: float = 4.0           # en píxeles lógicos (ya escalados por DPI)
    pen_color: str = "R"             # tecla de la paleta con la que arranca
    font_family: str = "Segoe UI Variable Display"
    font_size: float = 30.0
    snap_to_grid: bool = True        # las figuras se pegan a los puntos de la pizarra
    grid_spacing: int = 28
    animate: bool = True             # zoom animado + zoom-out tipo telescopio
    shadow: bool = True              # sombra suave bajo trazos y texto
    screenshot_dir: str = ""         # dónde guarda Ctrl+S (vacío = Imágenes\Pizarra Zoom)
    extra: dict = field(default_factory=dict)

    @property
    def screenshots_path(self) -> Path:
        if self.screenshot_dir:
            return Path(self.screenshot_dir).expanduser()
        return Path.home() / "Pictures" / "Pizarra Zoom"


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def load_config() -> Config:
    env = _load_dotenv(PROJECT_DIR / ".env")
    env.update({k: v for k, v in os.environ.items() if k.startswith("PIZARRA_")})

    cfg = Config()
    mapping = {
        "PIZARRA_HOTKEY_ZOOM": ("hotkey_zoom", str),
        "PIZARRA_HOTKEY_DRAW": ("hotkey_draw", str),
        "PIZARRA_HOTKEY_LIVE": ("hotkey_live", str),
        "PIZARRA_ZOOM_LEVEL": ("zoom_level", float),
        "PIZARRA_LIVE_ZOOM_LEVEL": ("live_zoom_level", float),
        "PIZARRA_PEN_WIDTH": ("pen_width", float),
        "PIZARRA_PEN_COLOR": ("pen_color", lambda v: v.strip().upper()[:1]),
        "PIZARRA_FONT": ("font_family", str),
        "PIZARRA_FONT_SIZE": ("font_size", float),
        "PIZARRA_SNAP_TO_GRID": ("snap_to_grid", _as_bool),
        "PIZARRA_GRID_SPACING": ("grid_spacing", int),
        "PIZARRA_ANIMATE": ("animate", _as_bool),
        "PIZARRA_SHADOW": ("shadow", _as_bool),
        "PIZARRA_SCREENSHOT_DIR": ("screenshot_dir", str),
    }
    for key, (attr, conv) in mapping.items():
        if env.get(key, "") != "":
            try:
                setattr(cfg, attr, conv(env[key]))
            except ValueError:
                print(f"[config] Valor inválido para {key}: {env[key]!r}; se usa el default.")
    if cfg.pen_color not in PALETTE:
        cfg.pen_color = "R"
    cfg.zoom_level = max(1.25, min(cfg.zoom_level, 16.0))
    cfg.live_zoom_level = max(1.25, min(cfg.live_zoom_level, 16.0))
    return cfg
