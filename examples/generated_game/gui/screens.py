"""Tkinter screens for Space Fractions.

Every screen is a ``Card`` whose parent is the shared ``Starfield``.  The
screens never import game logic directly; they receive callbacks and data from
``app.py`` so the pure logic layer remains unit-testable.
"""
from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.widgets import Card, FlatButton, Label, ProgressBar, StarRating
from game_logic import Game, GameState, ScoreStore


def primary_button(parent, text, command, width=18):
    """Primary action button in the game's accent colour."""
    return FlatButton(
        parent,
        text,
        command,
        bg=theme.ACCENT,
        hover=theme.ACCENT_HOVER,
        fg=theme.ON_ACCENT,
        size=theme.BTN_SIZE,
        width=width,
    )


def secondary_button(parent, text, command, width=18):
    """Standard navigation button."""
    return FlatButton(
        parent,
        text,
        command,
        bg=theme.BTN,
        hover=theme.BTN_HOVER,
        fg=theme.TEXT,
        size=theme.BTN_SIZE,
        width=width,
    )


class IntroScreen:
    def __init__(self, parent, on_start):
        self.card = Card(parent)
        self.on_start = on_start
        self._build()

    def _build(self):
        Label(
            self.card.body,
            text="MISSION BRIEFING",
            size=theme.H2,
            bold=True,
            color=theme.ACCENT,
        ).pack(pady=(0, 18))

        Label(
            self.card.body,
            text=(
                "Mission Control needs your fraction skills to fuel the rocket.\n"
                "Answer every question to keep the ship on course.\n"
                "Earn stars by getting the answers right!"
            ),
            size=theme.BODY,
            color=theme.TEXT,
            justify="center",
        ).pack(pady=(0, 24))

        primary_button(self.card.body, "Start mission", self.on_start, width=18).pack()


class MainMenuScreen:
    def __init__(self, parent, on_play, on_scores, on_help, on_quit):
        self.card = Card(parent)
        self._build(on_play, on_scores, on_help, on_quit)

    def _build(self, on_play, on_scores, on_help, on_quit):
        Label(
            self.card.body,
            text="Mission Control",
            size=theme.H2,
            bold=True,
            color=theme.ACCENT,
        ).pack(pady=(0, 22))

        primary_button(self.card.body, "Play Game", on_play, width=18).pack(pady=8)
        secondary_button(self.card.body, "View Score", on_scores, width=18).pack(pady=8)
        secondary_button(self.card.body, "Help", on_help, width=18).pack(pady=8)
        secondary_button(self.card.body, "Quit", on_quit, width=18).pack(pady=8)


class GameScreen:
    """Playing/Paused state machine driven by :class:`game_logic.Game`."""

    def __init__(self, parent, router, root, score_store, on_game_over, on_quit_to_menu):
        self.card = Card(parent)
        self.router = router
        self.root = root
        self.score_store = score_store
        self.on_game_over = on_game_over
        self.on_quit_to_menu = on_quit_to_menu
        self.game: Game | None = None
        self.answer_buttons: list[FlatButton] = []
        self.next_button: FlatButton | None = None
        self.pause_button: FlatButton | None = None

    def start_new_game(self, questions):
        self.game = Game(questions)
        self.router.show("game")

    def activate(self):
        if self.game is None:
            return
        self._bind_shortcuts()
        self.render()

    def deactivate(self):
        self._unbind_shortcuts()

    def render(self):
        if self.game is None:
            return

        for child in self.card.body.winfo_children():
            child.destroy()
        self.answer_buttons.clear()
        self.next_button = None
        self.pause_button = None

        top = tk.Frame(self.card.body, bg=theme.PANEL)
        top.pack(fill="x", pady=(0, 12))
        Label(
            top,
            text=f"Question {self.game.current_number} of {self.game.total_questions}",
            size=theme.BODY,
            color=theme.TEXT,
        ).pack(side="left")
        Label(
            top,
            text=f"Score: {self.game.score}",
            size=theme.BODY,
            bold=True,
            color=theme.GOLD,
        ).pack(side="right")

        progress = ProgressBar(self.card.body)
        progress.pack(fill="x", pady=(0, 18))
        progress.set(self.game.progress)

        Label(
            self.card.body,
            text=self.game.current_question.prompt,
            size=theme.BIG,
            bold=True,
            color=theme.TEXT,
            wraplength=860,
            justify="center",
        ).pack(pady=(0, 18))

        answers = tk.Frame(self.card.body, bg=theme.PANEL)
        answers.pack(pady=(0, 12))

        for index, option in enumerate(self.game.current_options):
            button = FlatButton(
                answers,
                text=option,
                command=lambda idx=index: self.choose(idx),
                bg=theme.BTN,
                hover=theme.BTN_HOVER,
                fg=theme.TEXT,
                size=22,
                width=14,
            )
            button.grid(row=index // 2, column=index % 2, padx=10, pady=8)
            self.answer_buttons.append(button)

        if self.game.answered:
            self._render_feedback()
        else:
            self.pause_button = FlatButton(
                self.card.body,
                text="Pause",
                command=self.pause,
                bg=theme.BTN,
                hover=theme.BTN_HOVER,
                fg=theme.TEXT,
                size=theme.SMALL,
                width=9,
            )
            self.pause_button.pack(pady=(8, 0))

    def _render_feedback(self):
        assert self.game is not None
        correct = self.game.last_answer_correct is True
        color = theme.GREEN if correct else theme.RED
        prefix = "Correct! " if correct else "Not quite. "
        Label(
            self.card.body,
            text=prefix + self.game.current_question.explanation,
            size=theme.BODY,
            bold=True,
            color=color,
            wraplength=760,
            justify="center",
        ).pack(pady=(0, 16))

        self._mark_answer_buttons()

        next_text = "See results" if self.game.is_last_question else "Next question"
        self.next_button = primary_button(self.card.body, next_text, self.next_question, width=18)
        self.next_button.pack(pady=(0, 8))

        self.pause_button = FlatButton(
            self.card.body,
            text="Pause",
            command=self.pause,
            bg=theme.BTN,
            hover=theme.BTN_HOVER,
            fg=theme.TEXT,
            size=theme.SMALL,
            width=9,
        )
        self.pause_button.pack(pady=(8, 0))

    def _mark_answer_buttons(self):
        assert self.game is not None
        for index, button in enumerate(self.answer_buttons):
            button.set_enabled(False)
            if index == self.game.correct_index:
                button.mark_correct()
            elif index == self.game.last_choice:
                button.mark_wrong()

    def choose(self, index):
        if self.game is None or self.game.answered or self.game.state is not GameState.PLAYING:
            return
        self.game.submit_answer(index)
        self.render()

    def next_question(self):
        if self.game is None or not self.game.answered:
            return
        self.game.next_question()
        if self.game.state is GameState.GAMEOVER:
            self.deactivate()
            self.on_game_over(self.game.score, self.game.total_questions)
        else:
            self.render()

    def pause(self):
        if self.game is None or self.game.state is not GameState.PLAYING:
            return
        self.game.pause()
        self.deactivate()
        self.router.show("paused")

    def resume(self):
        if self.game is None:
            return
        self.game.resume()
        self.router.show("game")

    def quit_to_menu(self):
        if self.game is not None:
            self.game.finish()
        self.deactivate()
        self.on_quit_to_menu()

    def _bind_shortcuts(self):
        self.root.bind("<Key-1>", lambda _event: self.choose(0))
        self.root.bind("<Key-2>", lambda _event: self.choose(1))
        self.root.bind("<Key-3>", lambda _event: self.choose(2))
        self.root.bind("<Key-4>", lambda _event: self.choose(3))
        self.root.bind("<Escape>", lambda _event: self.pause())

    def _unbind_shortcuts(self):
        for sequence in ("<Key-1>", "<Key-2>", "<Key-3>", "<Key-4>", "<Escape>"):
            self.root.unbind(sequence)


class PauseScreen:
    def __init__(self, parent, on_resume, on_quit_to_menu):
        self.card = Card(parent)
        self.on_resume = on_resume
        self.on_quit_to_menu = on_quit_to_menu
        self._build()

    def _build(self):
        Label(
            self.card.body,
            text="Mission Paused",
            size=theme.H1,
            bold=True,
            color=theme.GOLD,
        ).pack(pady=(0, 18))
        Label(
            self.card.body,
            text="The rocket is holding position.",
            size=theme.BODY,
            color=theme.MUTED,
        ).pack(pady=(0, 24))
        primary_button(self.card.body, "Resume", self.on_resume, width=18).pack(pady=8)
        secondary_button(self.card.body, "Quit to menu", self.on_quit_to_menu, width=18).pack(pady=8)


class EndScreen:
    def __init__(self, parent, on_play_again, on_main_menu):
        self.card = Card(parent)
        self.on_play_again = on_play_again
        self.on_main_menu = on_main_menu
        self.score = 0
        self.total = 1
        self._build()

    def _build(self):
        self.title = Label(
            self.card.body,
            text="Mission complete!",
            size=theme.H1,
            bold=True,
            color=theme.GOLD,
        )
        self.title.pack(pady=(0, 12))

        self.rating = StarRating(self.card.body, total=3)
        self.rating.pack(pady=(0, 12))

        self.score_label = Label(
            self.card.body,
            text="",
            size=theme.H2,
            bold=True,
            color=theme.TEXT,
        )
        self.score_label.pack(pady=(0, 22))

        primary_button(self.card.body, "Play again", self.on_play_again, width=18).pack(pady=8)
        secondary_button(self.card.body, "Main menu", self.on_main_menu, width=18).pack(pady=8)

    def set_result(self, score, total):
        self.score = score
        self.total = total
        stars = 3 if score / total >= 0.9 else 2 if score / total >= 0.6 else 1 if score / total >= 0.3 else 0
        self.rating.set(stars)
        self.score_label.configure(text=f"You scored {score} out of {total}")


class ScoresScreen:
    def __init__(self, parent, score_store: ScoreStore, on_back):
        self.card = Card(parent)
        self.score_store = score_store
        self.on_back = on_back
        self._build()

    def _build(self):
        Label(
            self.card.body,
            text="Best Missions",
            size=theme.H2,
            bold=True,
            color=theme.ACCENT,
        ).pack(pady=(0, 18))

        scores = self.score_store.load()
        if not scores:
            Label(
                self.card.body,
                text="No missions completed yet.",
                size=theme.BODY,
                color=theme.MUTED,
            ).pack(pady=(0, 22))
        else:
            for index, record in enumerate(scores):
                text = f"{index + 1}.  {record['score']} / {record['total']}"
                Label(
                    self.card.body,
                    text=text,
                    size=theme.BODY,
                    bold=index == 0,
                    color=theme.GOLD if index == 0 else theme.TEXT,
                ).pack(pady=4)

        secondary_button(self.card.body, "Back", self.on_back, width=18).pack(pady=(18, 0))


class HelpScreen:
    def __init__(self, parent, on_back):
        self.card = Card(parent)
        self.on_back = on_back
        self._build()

    def _build(self):
        Label(
            self.card.body,
            text="Flight Manual",
            size=theme.H2,
            bold=True,
            color=theme.ACCENT,
        ).pack(pady=(0, 16))

        rules = [
            "Read each fraction question carefully.",
            "Pick an answer by clicking it or pressing keys 1-4.",
            "Press Esc to pause the mission at any time.",
            "After every answer you will see an explanation.",
            "Score 90% for 3 stars, 60% for 2 stars, or 30% for 1 star.",
        ]
        for rule in rules:
            Label(
                self.card.body,
                text="• " + rule,
                size=theme.BODY,
                color=theme.TEXT,
                wraplength=700,
                justify="left",
            ).pack(anchor="w", pady=3)

        secondary_button(self.card.body, "Back", self.on_back, width=18).pack(pady=(18, 0))
