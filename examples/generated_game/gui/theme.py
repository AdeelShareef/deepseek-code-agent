"""Colours, sizes and fonts for the whole game. Provided by the agent: import, do not edit."""
import tkinter.font as tkfont

# --- palette (every text colour has >= 4.5:1 contrast on the colour behind it)
BG = "#070B1A"
BG_TOP = "#0B1442"
BG_BOTTOM = "#04060F"
PANEL = "#101A3A"
PANEL_HI = "#17265A"
BORDER = "#2A3C7A"
TEXT = "#F4F7FF"
MUTED = "#A9B5DC"
ACCENT = "#4C8DFF"
ACCENT_HOVER = "#6FA3FF"
ON_ACCENT = "#06122E"
GOLD = "#FFC857"
GREEN = "#2ED47A"
GREEN_DARK = "#1E9E5A"
RED = "#FF5C6C"
RED_DARK = "#C9404F"
PURPLE = "#8B5CF6"
BTN = "#1C2A5C"
BTN_HOVER = "#2A3D80"

# --- type scale (points)
TITLE = 48
H1 = 30
H2 = 22
BODY = 16
SMALL = 13
BTN_SIZE = 18
BIG = 60

WINDOW_SIZE = "1000x720"
WINDOW_MIN = (960, 680)

_FAMILY = None


def family() -> str:
    """First installed font from a preference list (looks right on Windows, macOS and Linux)."""
    global _FAMILY
    if _FAMILY is None:
        installed = set(tkfont.families())
        for name in ("SF Pro Display", "Helvetica Neue", "Segoe UI", "Arial", "Verdana", "DejaVu Sans"):
            if name in installed:
                _FAMILY = name
                break
        else:
            _FAMILY = "Helvetica"
    return _FAMILY


def font(size: int, bold: bool = False):
    return (family(), size, "bold") if bold else (family(), size)


def mix(c1: str, c2: str, t: float) -> str:
    """Blend two #rrggbb colours (t=0 -> c1, t=1 -> c2)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))
