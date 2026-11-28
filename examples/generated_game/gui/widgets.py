"""Reusable Tkinter widgets for Space Fractions.

FlatButton is intentionally built as a tk.Label rather than tk.Button because
macOS ignores bg/fg on native buttons. Every clickable control in the app must
use FlatButton so the colour palette is always respected.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from gui.theme import FONTS, PALETTE


class FlatButton(tk.Label):
    def __init__(
        self,
        master: tk.Misc,
        text: str,
        command: Optional[Callable[[], None]] = None,
        bg: Optional[str] = None,
        fg: Optional[str] = None,
        font: Optional[tuple] = None,
        padx: int = 18,
        pady: int = 12,
        hover_bg: Optional[str] = None,
        disabled_bg: Optional[str] = None,
        **kwargs,
    ) -> None:
        self.command = command
        self.default_bg = bg or PALETTE["button"]
        self.default_fg = fg or PALETTE["text"]
        self.hover_bg = hover_bg or PALETTE["button_hover"]
        self.disabled_bg = disabled_bg or PALETTE["button_disabled"]
        self._enabled = True

        super().__init__(
            master,
            text=text,
            bg=self.default_bg,
            fg=self.default_fg,
            font=font or FONTS["button"],
            padx=padx,
            pady=pady,
            cursor="hand2",
            **kwargs,
        )

        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_click(self, _event: tk.Event) -> None:
        if self._enabled and self.command is not None:
            self.command()

    def _on_enter(self, _event: tk.Event) -> None:
        if self._enabled:
            self.configure(bg=self.hover_bg)

    def _on_leave(self, _event: tk.Event) -> None:
        if self._enabled:
            self.configure(bg=self.default_bg)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        self.configure(
            cursor="hand2" if self._enabled else "arrow",
            bg=self.default_bg if self._enabled else self.disabled_bg,
            fg=self.default_fg if self._enabled else PALETTE["disabled_text"],
        )

    def set_colors(self, bg: str, fg: str, hover_bg: Optional[str] = None) -> None:
        self.default_bg = bg
        self.default_fg = fg
        self.hover_bg = hover_bg or bg
        self.configure(bg=bg, fg=fg)
