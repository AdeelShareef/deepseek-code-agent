"""Single source of truth for Space Fractions colours and fonts.

All widgets must take their colours from PALETTE and their fonts from FONTS.
This keeps the UI readable on both macOS and Windows, and avoids relying on
system theme colours.
"""

PALETTE = {
    "bg": "#0B1220",
    "surface": "#1E293B",
    "surface_alt": "#334155",
    "text": "#F8FAFC",
    "muted": "#CBD5E1",
    "accent": "#38BDF8",
    "accent_text": "#082F49",
    "button": "#334155",
    "button_hover": "#475569",
    "button_disabled": "#1E293B",
    "disabled_text": "#94A3B8",
    "correct": "#15803D",
    "on_correct": "#FFFFFF",
    "incorrect": "#B91C1C",
    "on_incorrect": "#FFFFFF",
    "feedback_correct": "#86EFAC",
    "feedback_incorrect": "#FCA5A5",
}

FONTS = {
    "title": ("Verdana", 30, "bold"),
    "subtitle": ("Verdana", 20, "bold"),
    "body": ("Verdana", 18),
    "small": ("Verdana", 14),
    "button": ("Verdana", 18, "bold"),
    "question": ("Verdana", 26, "bold"),
    "option": ("Verdana", 20),
    "score": ("Verdana", 18, "bold"),
}
