"""Game state machine and scoring rules for Space Fractions."""
from __future__ import annotations

import random
from enum import Enum
from typing import Sequence

from .question import Question


class GameState(str, Enum):
    PLAYING = "Playing"
    PAUSED = "Paused"
    GAMEOVER = "GameOver"


class Game:
    """A single run through a prepared list of fraction questions.

    The class owns the UML state machine: Playing, Paused, GameOver.  Options
    are shuffled once at construction so the GUI only ever renders the current
    question and the currently active answer order.
    """

    def __init__(self, questions: Sequence[Question], seed: int | None = None):
        if not questions:
            raise ValueError("Game requires at least one question")
        self._source_questions = tuple(questions)
        self._state = GameState.PLAYING
        self._index = 0
        self._score = 0
        self._answered = False
        self._last_choice: int | None = None
        self._last_answer_correct: bool | None = None
        self._rng = random.Random(seed)
        self._rounds = [self._prepare_round(question) for question in self._source_questions]

    def _prepare_round(self, question: Question) -> tuple[Question, tuple[str, ...], int]:
        options = list(question.options)
        self._rng.shuffle(options)
        shuffled = tuple(options)
        correct_index = shuffled.index(question.answer)
        return question, shuffled, correct_index

    @property
    def state(self) -> GameState:
        return self._state

    @property
    def score(self) -> int:
        return self._score

    @property
    def total_questions(self) -> int:
        return len(self._rounds)

    @property
    def current_number(self) -> int:
        """1-based position of the current question."""
        return self._index + 1

    @property
    def current_index(self) -> int:
        return self._index

    @property
    def answered(self) -> bool:
        return self._answered

    @property
    def last_choice(self) -> int | None:
        return self._last_choice

    @property
    def last_answer_correct(self) -> bool | None:
        return self._last_answer_correct

    @property
    def is_last_question(self) -> bool:
        return self._index == len(self._rounds) - 1

    @property
    def progress(self) -> float:
        """Fraction of questions reached (0.0 before the first question)."""
        return self._index / self.total_questions

    @property
    def percent(self) -> float:
        return round(self._score / self.total_questions * 100, 1)

    @property
    def stars(self) -> int:
        if self.percent >= 90:
            return 3
        if self.percent >= 60:
            return 2
        if self.percent >= 30:
            return 1
        return 0

    @property
    def current_question(self) -> Question:
        return self._rounds[self._index][0]

    @property
    def current_options(self) -> tuple[str, ...]:
        return self._rounds[self._index][1]

    @property
    def correct_index(self) -> int:
        return self._rounds[self._index][2]

    def pause(self) -> None:
        if self._state is GameState.PLAYING:
            self._state = GameState.PAUSED

    def resume(self) -> None:
        if self._state is GameState.PAUSED:
            self._state = GameState.PLAYING

    def submit_answer(self, option_index: int) -> bool:
        """Record an answer for the current question and return correctness."""
        if self._state is not GameState.PLAYING:
            raise RuntimeError("Cannot answer while the game is not playing")
        if self._answered:
            raise RuntimeError("Current question has already been answered")
        if not 0 <= option_index < len(self.current_options):
            raise IndexError("Answer index out of range")

        self._answered = True
        self._last_choice = option_index
        self._last_answer_correct = option_index == self.correct_index
        if self._last_answer_correct:
            self._score += 1
        return self._last_answer_correct

    def next_question(self) -> None:
        """Advance to the next question, or move to GameOver after the last."""
        if not self._answered:
            raise RuntimeError("Answer the current question before advancing")
        if self._state is GameState.GAMEOVER:
            raise RuntimeError("Game is already over")

        if self.is_last_question:
            self._state = GameState.GAMEOVER
        else:
            self._index += 1
            self._answered = False
            self._last_choice = None
            self._last_answer_correct = None

    def finish(self) -> None:
        """Force the run to GameOver (used when quitting or testing)."""
        self._state = GameState.GAMEOVER
