"""Tkinter desktop UI for Space Fractions."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from game.logic import (
    DEFAULT_QUESTIONS_PATH,
    DEFAULT_SCORES_PATH,
    Game,
    GameplayError,
    ScoreStore,
    load_questions,
    sample_questions,
)
from gui.theme import FONTS, PALETTE
from gui.widgets import FlatButton


class SpaceFractionsApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Space Fractions")
        self.root.geometry("1000x720")
        self.root.minsize(900, 650)
        self.root.configure(bg=PALETTE["bg"])

        self.score_store = ScoreStore(DEFAULT_SCORES_PATH)
        self.questions = self._load_questions()
        self.game: Game | None = None
        self.option_buttons: list[FlatButton] = []
        self.next_button: FlatButton | None = None
        self.pause_button: FlatButton | None = None
        self.feedback_label: tk.Label | None = None
        self.score_label: tk.Label | None = None
        self.progress_label: tk.Label | None = None

        self.show_intro()

    # ---------- helpers ----------

    def _clear_and_frame(self) -> tk.Frame:
        for child in self.root.winfo_children():
            child.destroy()
        frame = tk.Frame(self.root, bg=PALETTE["bg"])
        frame.pack(fill="both", expand=True, padx=40, pady=30)
        return frame

    def _label(
        self,
        parent: tk.Misc,
        text: str,
        font: tuple | None = None,
        fg: str | None = None,
        bg: str | None = None,
        **kwargs,
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            font=font or FONTS["body"],
            fg=fg or PALETTE["text"],
            bg=bg or PALETTE["bg"],
            **kwargs,
        )

    def _load_questions(self):
        try:
            return load_questions(DEFAULT_QUESTIONS_PATH)
        except (FileNotFoundError, ValueError) as exc:
            messagebox.showerror(
                "Question loading error",
                f"Could not load questions from {DEFAULT_QUESTIONS_PATH.name}.\n"
                f"Details: {exc}\n\nUsing built-in questions instead.",
            )
            return sample_questions()

    # ---------- screens ----------

    def show_intro(self) -> None:
        frame = self._clear_and_frame()
        self._label(
            frame,
            "Space Fractions",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(80, 10))
        self._label(
            frame,
            "A 6th Grade Fraction Adventure",
            font=FONTS["subtitle"],
        ).pack(pady=(0, 40))
        self._label(
            frame,
            "Solve fraction questions, earn points, and track your best score.",
            font=FONTS["body"],
            fg=PALETTE["muted"],
        ).pack(pady=(0, 40))

        FlatButton(
            frame,
            text="Start Mission",
            command=self.show_menu,
            bg=PALETTE["accent"],
            fg=PALETTE["accent_text"],
            font=FONTS["button"],
            padx=48,
            pady=16,
        ).pack(pady=20)

    def show_menu(self) -> None:
        frame = self._clear_and_frame()
        self._label(
            frame,
            "Main Menu",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(40, 30))

        buttons = [
            ("Play Game", self.start_game, True),
            ("View Score", self.show_score, False),
            ("Help", self.show_help, False),
            ("Admin: Reload questions.json", self.reload_questions, False),
            ("Quit", self.root.destroy, False),
        ]
        for text, command, accent in buttons:
            FlatButton(
                frame,
                text=text,
                command=command,
                bg=PALETTE["accent"] if accent else PALETTE["button"],
                fg=PALETTE["accent_text"] if accent else PALETTE["text"],
                font=FONTS["button"],
                padx=40,
                pady=14,
            ).pack(pady=10, fill="x")

    def start_game(self) -> None:
        self.game = Game(self.questions, shuffle=True)
        self.show_playing()

    def show_playing(self) -> None:
        if self.game is None:
            self.show_menu()
            return

        question = self.game.current_question()
        if question is None:
            if self.game.state == Game.GAME_OVER:
                self._record_score()
                self.show_game_over()
            else:
                self.show_menu()
            return

        frame = self._clear_and_frame()
        self._build_top_bar(frame)

        self._label(
            frame,
            question.prompt,
            font=FONTS["question"],
            fg=PALETTE["accent"],
            wraplength=820,
            justify="center",
        ).pack(pady=(20, 20))

        options_frame = tk.Frame(frame, bg=PALETTE["bg"])
        options_frame.pack(fill="x", pady=20)

        self.option_buttons = []
        for idx, option in enumerate(question.options):
            button = FlatButton(
                options_frame,
                text=option,
                command=lambda selected=idx: self._on_answer(selected),
                bg=PALETTE["surface_alt"],
                fg=PALETTE["text"],
                font=FONTS["option"],
                padx=30,
                pady=14,
            )
            button.pack(pady=8, fill="x")
            self.option_buttons.append(button)

        self.feedback_label = self._label(
            frame,
            "Choose an answer to continue.",
            font=FONTS["body"],
            fg=PALETTE["muted"],
        )
        self.feedback_label.pack(pady=10)

        self.next_button = FlatButton(
            frame,
            text="Next",
            command=self._on_next,
            bg=PALETTE["accent"],
            fg=PALETTE["accent_text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        )
        self.next_button.pack(pady=10)
        self.next_button.set_enabled(False)

        self._update_status_labels()

    def _build_top_bar(self, frame: tk.Frame) -> None:
        top = tk.Frame(frame, bg=PALETTE["bg"])
        top.pack(fill="x", pady=(0, 20))

        self.progress_label = self._label(
            top,
            "",
            font=FONTS["small"],
            fg=PALETTE["muted"],
        )
        self.progress_label.pack(side="left")

        self.score_label = self._label(
            top,
            "",
            font=FONTS["score"],
            fg=PALETTE["accent"],
        )
        self.score_label.pack(side="left", padx=30)

        self.pause_button = FlatButton(
            top,
            text="Pause",
            command=self._on_pause,
            bg=PALETTE["button"],
            fg=PALETTE["text"],
            font=FONTS["small"],
            padx=14,
            pady=6,
        )
        self.pause_button.pack(side="right")

    def _update_status_labels(self) -> None:
        if self.game is None:
            return
        self.progress_label.configure(
            text=f"Question {self.game.current_index + 1} of {self.game.total_questions}"
        )
        self.score_label.configure(text=f"Score: {self.game.score}")

    def show_paused(self) -> None:
        frame = self._clear_and_frame()
        self._label(
            frame,
            "Paused",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(100, 20))
        self._label(
            frame,
            "Your mission is waiting.",
            font=FONTS["body"],
            fg=PALETTE["muted"],
        ).pack(pady=(0, 40))

        FlatButton(
            frame,
            text="Resume",
            command=self._on_resume,
            bg=PALETTE["accent"],
            fg=PALETTE["accent_text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=10, fill="x")

        FlatButton(
            frame,
            text="Main Menu",
            command=self.show_menu,
            bg=PALETTE["button"],
            fg=PALETTE["text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=10, fill="x")

    def show_game_over(self) -> None:
        if self.game is None:
            self.show_menu()
            return

        frame = self._clear_and_frame()
        self._label(
            frame,
            "Mission Complete",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(60, 20))

        percent = self.game.percent_score()
        self._label(
            frame,
            f"Score: {self.game.score} / {self.game.total_questions}",
            font=FONTS["subtitle"],
            fg=PALETTE["text"],
        ).pack(pady=10)
        self._label(
            frame,
            f"Accuracy: {percent}%",
            font=FONTS["subtitle"],
            fg=PALETTE["accent"],
        ).pack(pady=10)

        if percent == 100:
            message = "Outstanding! You solved every fraction correctly."
        elif percent >= 75:
            message = "Great work! You are ready for harder fractions."
        elif percent >= 50:
            message = "Good effort. Keep practising your fraction skills."
        else:
            message = "Keep going! Review the help screen and try again."

        self._label(
            frame,
            message,
            font=FONTS["body"],
            fg=PALETTE["muted"],
        ).pack(pady=20)

        FlatButton(
            frame,
            text="Play Again",
            command=self.start_game,
            bg=PALETTE["accent"],
            fg=PALETTE["accent_text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=10, fill="x")

        FlatButton(
            frame,
            text="Main Menu",
            command=self.show_menu,
            bg=PALETTE["button"],
            fg=PALETTE["text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=10, fill="x")

    def show_score(self) -> None:
        frame = self._clear_and_frame()
        self._label(
            frame,
            "Score History",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(40, 20))

        records = self.score_store.load()
        if not records:
            self._label(
                frame,
                "No scores yet. Play a game to set your first score!",
                font=FONTS["body"],
                fg=PALETTE["muted"],
            ).pack(pady=30)
        else:
            best = self.score_store.best()
            latest = records[-1]
            self._label(
                frame,
                f"Latest: {latest.score} / {latest.total} ({latest.percent_score()}%)",
                font=FONTS["subtitle"],
                fg=PALETTE["text"],
            ).pack(pady=10)
            if best is not None:
                self._label(
                    frame,
                    f"Best: {best.score} / {best.total} ({best.percent_score()}%)",
                    font=FONTS["subtitle"],
                    fg=PALETTE["accent"],
                ).pack(pady=10)

        FlatButton(
            frame,
            text="Back to Menu",
            command=self.show_menu,
            bg=PALETTE["button"],
            fg=PALETTE["text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=20, fill="x")

    def show_help(self) -> None:
        frame = self._clear_and_frame()
        self._label(
            frame,
            "Help",
            font=FONTS["title"],
            fg=PALETTE["accent"],
        ).pack(pady=(40, 20))

        help_text = (
            "1. Click Play Game to start a mission.\n"
            "2. Read the fraction question and choose one answer.\n"
            "3. Feedback appears immediately after every answer.\n"
            "4. Use Pause to take a break and Resume to continue.\n"
            "5. Your score is saved automatically when you finish.\n\n"
            "Fractions such as 3/4 mean three quarters. Use the same "
            "fraction notation in your mind while calculating."
        )
        self._label(
            frame,
            help_text,
            font=FONTS["body"],
            fg=PALETTE["muted"],
            justify="left",
            wraplength=820,
        ).pack(pady=20)

        self._label(
            frame,
            "Admins can edit questions.json and click 'Admin: Reload questions.json' "
            "from the main menu. No login is required.",
            font=FONTS["small"],
            fg=PALETTE["disabled_text"],
            justify="left",
            wraplength=820,
        ).pack(pady=20)

        FlatButton(
            frame,
            text="Back to Menu",
            command=self.show_menu,
            bg=PALETTE["button"],
            fg=PALETTE["text"],
            font=FONTS["button"],
            padx=40,
            pady=12,
        ).pack(pady=20, fill="x")

    def reload_questions(self) -> None:
        try:
            self.questions = load_questions(DEFAULT_QUESTIONS_PATH)
        except (FileNotFoundError, ValueError) as exc:
            messagebox.showerror(
                "Question loading error",
                f"Could not reload questions from {DEFAULT_QUESTIONS_PATH.name}.\n"
                f"Details: {exc}",
            )
            return
        messagebox.showinfo(
            "Questions updated",
            f"Loaded {len(self.questions)} questions from {DEFAULT_QUESTIONS_PATH.name}.",
        )
        self.show_menu()

    # ---------- game actions ----------

    def _on_answer(self, selected_index: int) -> None:
        if self.game is None or self.game.state != Game.PLAYING:
            return
        question = self.game.current_question()
        if question is None:
            return

        try:
            is_correct = self.game.submit_answer(selected_index)
        except GameplayError:
            return

        for idx, button in enumerate(self.option_buttons):
            button.set_enabled(False)
            if idx == question.correct_index:
                button.set_colors(PALETTE["correct"], PALETTE["on_correct"])
            elif idx == selected_index:
                button.set_colors(PALETTE["incorrect"], PALETTE["on_incorrect"])
            else:
                button.set_colors(PALETTE["button_disabled"], PALETTE["disabled_text"])

        if self.feedback_label is not None:
            if is_correct:
                self.feedback_label.configure(
                    text="Correct! +1 point",
                    fg=PALETTE["feedback_correct"],
                )
            else:
                self.feedback_label.configure(
                    text=f"Not quite. The correct answer is option {question.correct_index + 1}.",
                    fg=PALETTE["feedback_incorrect"],
                )

        if self.pause_button is not None:
            self.pause_button.set_enabled(False)
        if self.next_button is not None:
            self.next_button.set_enabled(True)
        self._update_status_labels()

    def _on_next(self) -> None:
        if self.game is None or self.game.last_result is None:
            return
        self.game.next_question()
        if self.game.state == Game.GAME_OVER:
            self._record_score()
            self.show_game_over()
        else:
            self.show_playing()

    def _on_pause(self) -> None:
        if self.game is None or self.game.last_result is not None:
            return
        self.game.pause()
        self.show_paused()

    def _on_resume(self) -> None:
        if self.game is None:
            return
        self.game.resume()
        self.show_playing()

    def _record_score(self) -> None:
        if self.game is None:
            return
        try:
            self.score_store.add(self.game.score, self.game.total_questions)
        except (OSError, ValueError) as exc:
            messagebox.showwarning(
                "Score not saved",
                f"Could not save the score: {exc}",
            )


def main() -> None:
    app = SpaceFractionsApp()
    app.root.mainloop()
