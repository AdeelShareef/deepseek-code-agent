"""Reusable Tkinter widgets (no images, no extra packages). Provided by the agent: import, do not edit.

FlatButton, Label, Card, ProgressBar, StarRating, Starfield (animated space background),
Router (switch between screens)."""
import math
import random
import tkinter as tk

from gui import theme


def Label(parent, text="", size=theme.BODY, bold=False, color=theme.TEXT, bg=None, **kw):
    """tk.Label with theme font and a background that matches the parent."""
    if bg is None:
        try:
            bg = parent.cget("bg")
        except tk.TclError:
            bg = theme.PANEL
    return tk.Label(parent, text=text, font=theme.font(size, bold), fg=color, bg=bg, **kw)


class FlatButton(tk.Label):
    """Clickable button built from a Label. Colours are honoured on macOS AND Windows
    (a real tk.Button ignores its background on macOS)."""

    def __init__(self, parent, text, command=None, *, bg=theme.BTN, hover=theme.BTN_HOVER, fg=theme.TEXT,
                 size=theme.BTN_SIZE, width=18, padx=24, pady=12):
        super().__init__(parent, text=text, bg=bg, fg=fg, font=theme.font(size, True), width=width,
                         padx=padx, pady=pady, cursor="hand2", takefocus=1,
                         highlightthickness=2, highlightbackground=bg, highlightcolor=theme.ACCENT_HOVER)
        self._command, self._enabled = command, True
        self._base = (bg, hover, fg)
        self.bind("<Enter>", lambda e: self._paint(self._base[1]))
        self.bind("<Leave>", lambda e: self._paint(self._base[0]))
        self.bind("<ButtonPress-1>", lambda e: self._paint(theme.mix(self._base[0], "#000000", 0.25)))
        self.bind("<ButtonRelease-1>", self._released)
        self.bind("<Return>", lambda e: self._invoke())
        self.bind("<space>", lambda e: self._invoke())

    def _paint(self, color):
        if self._enabled:
            self.configure(bg=color, highlightbackground=color)

    def _released(self, event):
        if not self._enabled:
            return
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        self._paint(self._base[1] if inside else self._base[0])
        if inside:
            self._invoke()

    def _invoke(self):
        if self._enabled and self._command:
            self._command()

    # --- state helpers
    def set_command(self, command):
        self._command = command

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        if enabled:
            self.configure(bg=self._base[0], fg=self._base[2], cursor="hand2", highlightbackground=self._base[0])
        else:
            self.configure(bg=theme.mix(self._base[0], theme.BG, 0.55), fg=theme.MUTED, cursor="arrow",
                           highlightbackground=theme.mix(self._base[0], theme.BG, 0.55))

    def set_style(self, bg, hover=None, fg=theme.TEXT):
        self._base = (bg, hover or bg, fg)
        self.configure(bg=bg, fg=fg, highlightbackground=bg)

    def mark_correct(self):
        self.set_style(theme.GREEN_DARK, theme.GREEN_DARK, "#FFFFFF")

    def mark_wrong(self):
        self.set_style(theme.RED_DARK, theme.RED_DARK, "#FFFFFF")

    def reset(self, bg=theme.BTN, hover=theme.BTN_HOVER):
        self.set_style(bg, hover, theme.TEXT)
        self.set_enabled(True)


class Card(tk.Frame):
    """Rounded-look panel. Put children in `card.body`."""

    def __init__(self, parent, pad=28, bg=theme.PANEL, border=theme.BORDER):
        super().__init__(parent, bg=bg, highlightthickness=2, highlightbackground=border)
        self.body = tk.Frame(self, bg=bg)
        self.body.pack(padx=pad, pady=pad, fill="both", expand=True)


class ProgressBar(tk.Canvas):
    def __init__(self, parent, height=12, fill=theme.ACCENT, track=theme.BG, bg=None):
        super().__init__(parent, height=height, bd=0, highlightthickness=0,
                         bg=bg or parent.cget("bg"))
        self._fill, self._track, self._value = fill, track, 0.0
        self.bind("<Configure>", lambda e: self._draw())

    def set(self, fraction: float):
        self._value = max(0.0, min(1.0, fraction))
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_rectangle(0, 0, w, h, fill=self._track, outline="")
        if self._value > 0:
            self.create_rectangle(0, 0, max(h, w * self._value), h, fill=self._fill, outline="")


class StarRating(tk.Canvas):
    """Shows `total` stars, `earned` of them in gold."""

    def __init__(self, parent, total=3, size=34, bg=None):
        super().__init__(parent, width=total * size * 1.4, height=size * 1.3, bd=0, highlightthickness=0,
                         bg=bg or parent.cget("bg"))
        self._total, self._size = total, size
        self.set(0)

    def set(self, earned: int):
        self.delete("all")
        s = self._size
        for i in range(self._total):
            cx, cy = s * 0.7 + i * s * 1.4, s * 0.68
            pts = []
            for k in range(10):
                r = s * 0.62 if k % 2 == 0 else s * 0.26
                a = -math.pi / 2 + k * math.pi / 5
                pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
            on = i < earned
            self.create_polygon(pts, fill=theme.GOLD if on else theme.BORDER, outline="")


class Starfield(tk.Canvas):
    """Animated space background: gradient, twinkling stars, a ringed planet, a floating rocket and
    an occasional shooting star. Create screens with `parent=starfield`, then `starfield.show(screen)`."""

    def __init__(self, parent, stars=150, planet=True, rocket=True):
        super().__init__(parent, bg=theme.BG, bd=0, highlightthickness=0)
        self._planet, self._rocket = planet, rocket
        self._stars = [(random.random(), random.random(), random.random() * 6.28, random.choice((1, 1, 2, 2, 3)))
                       for _ in range(stars)]
        self._star_ids, self._anchors, self._content = [], [], None
        self._size, self._tick, self._after = (0, 0), 0, None
        self.bind("<Configure>", self._on_resize)
        self.bind("<Destroy>", lambda e: self.stop() if e.widget is self else None)

    # ----- public API
    def show(self, widget, relx=0.5, rely=0.5, dy=0):
        """Show `widget` (a child of this Starfield) centred; replaces the previous screen."""
        if self._content is not None:
            self.itemconfigure(self._content[0], state="hidden")
        item = self.create_window(0, 0, window=widget, anchor="center")
        self._content = (item, relx, rely, dy)
        self._anchors = [a for a in self._anchors if a[0] != item] + [(item, relx, rely, dy)]
        self._place()

    def add_text(self, text, relx=0.5, rely=0.5, dy=0, size=theme.TITLE, bold=True, color=theme.TEXT, tag="text"):
        """Free-floating text on the sky (with a soft shadow). Remove with clear_texts()."""
        sh = self.create_text(2, 3, text=text, font=theme.font(size, bold), fill=theme.BG, tags=(tag,))
        it = self.create_text(0, 0, text=text, font=theme.font(size, bold), fill=color, tags=(tag,))
        self._anchors += [(sh, relx, rely, dy + 3), (it, relx, rely, dy)]
        self._place()
        return it

    def clear_texts(self, tag="text"):
        for item in self.find_withtag(tag):
            self._anchors = [a for a in self._anchors if a[0] != item]
        self.delete(tag)

    def start(self):
        if self._after is None:
            self._animate()

    def stop(self):
        if self._after is not None:
            try:
                self.after_cancel(self._after)
            except tk.TclError:
                pass
            self._after = None

    # ----- drawing
    def _on_resize(self, event):
        if (event.width, event.height) == self._size or event.width < 50:
            return
        self._size = (event.width, event.height)
        self._draw_scene()
        self._place()

    def _draw_scene(self):
        w, h = self._size
        for tag in ("bg", "star", "deco", "rocket"):
            self.delete(tag)
        bands = 48
        for i in range(bands):
            c = theme.mix(theme.BG_TOP, theme.BG_BOTTOM, i / (bands - 1))
            self.create_rectangle(0, h * i / bands, w, h * (i + 1) / bands + 1, fill=c, outline="", tags=("bg",))
        if self._planet:
            r = min(w, h) * 0.34
            cx, cy = w * 0.9, h * 1.02
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#1B2A6B", outline="#2F4AA8", width=2, tags=("deco",))
            self.create_oval(cx - r * 0.55, cy - r * 0.8, cx - r * 0.1, cy - r * 0.5, fill="#223480", outline="", tags=("deco",))
            self.create_arc(cx - r * 1.5, cy - r * 0.45, cx + r * 1.5, cy + r * 0.45, start=8, extent=164,
                            style="arc", outline=theme.PURPLE, width=3, tags=("deco",))
            moon = min(w, h) * 0.035
            self.create_oval(w * 0.12 - moon, h * 0.82 - moon, w * 0.12 + moon, h * 0.82 + moon,
                             fill="#8A94C8", outline="", tags=("deco",))
        self._star_ids = []
        for rx, ry, phase, size in self._stars:
            x, y = rx * w, ry * h * 0.97
            sid = self.create_oval(x, y, x + size, y + size, fill="#FFFFFF", outline="", tags=("star",))
            self._star_ids.append(sid)
        if self._rocket:
            self._draw_rocket(w * 0.84, h * 0.2, min(w, h) / 700)
        for tag in ("bg", "deco", "star", "rocket"):
            self.tag_lower(tag)
        self.tag_lower("bg")

    def _draw_rocket(self, x, y, k):
        k = max(k, 0.7)
        t = ("rocket",)
        self.create_polygon(x - 14 * k, y + 24 * k, x - 30 * k, y + 52 * k, x - 12 * k, y + 44 * k, fill=theme.RED, outline="", tags=t)
        self.create_polygon(x + 14 * k, y + 24 * k, x + 30 * k, y + 52 * k, x + 12 * k, y + 44 * k, fill=theme.RED, outline="", tags=t)
        self.create_polygon(x, y - 46 * k, x + 18 * k, y - 8 * k, x + 16 * k, y + 40 * k, x - 16 * k, y + 40 * k,
                            x - 18 * k, y - 8 * k, fill="#E8EEFF", outline="#9FB1E8", width=2, tags=t, smooth=False)
        self.create_polygon(x, y - 46 * k, x + 15 * k, y - 16 * k, x - 15 * k, y - 16 * k, fill=theme.RED, outline="", tags=t)
        self.create_oval(x - 9 * k, y - 6 * k, x + 9 * k, y + 12 * k, fill=theme.ACCENT, outline="#FFFFFF", width=2, tags=t)
        self.create_polygon(x - 9 * k, y + 42 * k, x + 9 * k, y + 42 * k, x, y + 70 * k, fill=theme.GOLD, outline="", tags=t)

    def _place(self):
        w, h = self._size
        for item, rx, ry, dy in self._anchors:
            try:
                self.coords(item, w * rx, h * ry + dy)
            except tk.TclError:
                pass

    # ----- animation
    def _animate(self):
        if not self.winfo_exists():
            return
        self._tick += 1
        t = self._tick
        for i, sid in enumerate(self._star_ids):
            if (i + t) % 3 == 0:
                phase = self._stars[i][2]
                level = 0.55 + 0.45 * math.sin(t * 0.18 + phase)
                self.itemconfigure(sid, fill=theme.mix(theme.BG_TOP, "#FFFFFF", level))
        if self._rocket:
            self.move("rocket", 0, math.sin(t * 0.07) * 0.9)
        if t % 140 == 0:
            self._shoot()
        self._after = self.after(70, self._animate)

    def _shoot(self):
        w, h = self._size
        if w < 100:
            return
        x, y = random.uniform(0.1, 0.7) * w, random.uniform(0.02, 0.3) * h
        line = self.create_line(x, y, x + 60, y + 24, fill="#FFFFFF", width=2, tags=("deco",))
        self.tag_lower(line, "star")

        def step(n=0):
            if n > 10 or not self.winfo_exists():
                self.delete(line)
                return
            self.move(line, 26, 10)
            self.after(35, lambda: step(n + 1))
        step()


class Router:
    """Switch between named screens: router.add("menu", screen); router.show("menu")."""

    def __init__(self, starfield: Starfield):
        self.starfield, self.screens, self.current = starfield, {}, None
        self.on_show = {}

    def add(self, name, widget, on_show=None, **place):
        self.screens[name] = (widget, place)
        if on_show:
            self.on_show[name] = on_show

    def show(self, name):
        widget, place = self.screens[name]
        self.current = name
        self.starfield.clear_texts()
        self.starfield.show(widget, **place)
        if name in self.on_show:
            self.on_show[name]()
