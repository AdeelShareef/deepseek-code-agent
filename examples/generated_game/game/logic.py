"""Core game logic for Space Fractions.

This module deliberately avoids importing any GUI libraries so it can be unit
tested independently of Tkinter.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

DEFAULT_QUESTIONS_PATH = Path(__file__).resolve().parents[1] / "questions.json"
DEFAULT_SCORES_PATH = Path(__file__).resolve().parents[1] / "scores.json"


class QuestionValidationError(ValueError):
    """Raised when question data is malformed."""


class GameplayError(RuntimeError):
    """Raised when an invalid game-state transition is attempted."""


@dataclass(frozen=True)
class Question:
    id: str
    prompt: str
    options: List[str]
    correct_index: int

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise QuestionValidationError("Question id must be a non-empty string")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise QuestionValidationError("Question prompt must be a non-empty string")
        if not isinstance(self.options, list) or len(self.options) < 2:
            raise QuestionValidationError("Question must have at least two options")
        if any(not isinstance(option, str) or not option.strip() for option in self.options):
            raise QuestionValidationError("Every option must be a non-empty string")
        if isinstance(self.correct_index, bool) or not isinstance(self.correct_index, int):
            raise QuestionValidationError("correct_index must be an integer")
        if self.correct_index < 0 or self.correct_index >= len(self.options):
            raise QuestionValidationError("correct_index must point to an option")

    def get_prompt(self) -> str:
        return self.prompt

    def get_options(self) -> List[str]:
        return list(self.options)


def question_from_dict(data: Any) -> Question:
    if not isinstance(data, dict):
        raise QuestionValidationError("Each question must be a JSON object")
    try:
        return Question(
            id=data["id"],
            prompt=data["prompt"],
            options=list(data["options"]),
            correct_index=data["correct_index"],
        )
    except KeyError as exc:
        raise QuestionValidationError(f"Missing question field: {exc.args[0]}") from exc


def question_to_dict(question: Question) -> Dict[str, Any]:
    return {
        "id": question.id,
        "prompt": question.prompt,
        "options": list(question.options),
        "correct_index": question.correct_index,
    }


def _normalise_questions_payload(payload: Any) -> List[Any]:
    if isinstance(payload, dict):
        if "questions" not in payload:
            raise QuestionValidationError("JSON object must contain a 'questions' list")
        payload = payload["questions"]
    if not isinstance(payload, list) or not payload:
        raise QuestionValidationError("questions.json must contain a non-empty questions list")
    return payload


def load_questions(path: Path | str = DEFAULT_QUESTIONS_PATH) -> List[Question]:
    """Load and validate questions from a JSON file."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as file:
        payload = json.load(file)
    question_payloads = _normalise_questions_payload(payload)
    return [question_from_dict(item) for item in question_payloads]


def save_questions(questions: Iterable[Question], path: Path | str = DEFAULT_QUESTIONS_PATH) -> None:
    """Save questions as a JSON file in the format expected by load_questions."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"questions": [question_to_dict(question) for question in questions]}
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)


class QuestionBank:
    """Small collection wrapper used by the game and admin flows."""

    def __init__(self, questions: Iterable[Question]) -> None:
        self.questions = list(questions)
        if not self.questions:
            raise QuestionValidationError("A question bank must contain at least one question")

    def __len__(self) -> int:
        return len(self.questions)

    def __iter__(self):
        return iter(self.questions)

    def __getitem__(self, index: int) -> Question:
        return self.questions[index]

    @classmethod
    def from_file(cls, path: Path | str = DEFAULT_QUESTIONS_PATH) -> "QuestionBank":
        return cls(load_questions(path))

    def save(self, path: Path | str = DEFAULT_QUESTIONS_PATH) -> None:
        save_questions(self.questions, path)


class Game:
    """State machine for one play-through.

    States are the same as the UML state diagram: Playing, Paused, GameOver.
    """

    PLAYING = "Playing"
    PAUSED = "Paused"
    GAME_OVER = "GameOver"

    def __init__(self, questions: Iterable[Question], shuffle: bool = False, seed: Optional[int] = None) -> None:
        self.questions = list(questions)
        if not self.questions:
            raise ValueError("At least one question is required")
        if shuffle:
            random.Random(seed).shuffle(self.questions)
        self.total_questions = len(self.questions)
        self.current_index = 0
        self.score = 0
        self.state = self.PLAYING
        self.last_result: Optional[bool] = None

    @property
    def answered_current(self) -> bool:
        return self.last_result is not None

    @property
    def is_finished(self) -> bool:
        return self.state == self.GAME_OVER

    @property
    def has_next(self) -> bool:
        return self.current_index + 1 < self.total_questions

    def current_question(self) -> Optional[Question]:
        if self.state == self.GAME_OVER or self.current_index >= self.total_questions:
            return None
        return self.questions[self.current_index]

    def submit_answer(self, selected_index: int) -> bool:
        self._ensure_playing()
        question = self.current_question()
        if question is None:
            raise GameplayError("No current question")
        if self.last_result is not None:
            raise GameplayError("Current question has already been answered")
        if (
            isinstance(selected_index, bool)
            or not isinstance(selected_index, int)
            or selected_index < 0
            or selected_index >= len(question.options)
        ):
            raise GameplayError("Invalid answer index")
        self.last_result = selected_index == question.correct_index
        if self.last_result:
            self.score += 1
        return self.last_result

    def next_question(self) -> None:
        self._ensure_playing()
        if self.last_result is None:
            raise GameplayError("Answer the current question before advancing")
        self.last_result = None
        self.current_index += 1
        if self.current_index >= self.total_questions:
            self.state = self.GAME_OVER

    def pause(self) -> None:
        if self.state == self.PLAYING:
            self.state = self.PAUSED

    def resume(self) -> None:
        if self.state == self.PAUSED:
            self.state = self.PLAYING

    def game_over(self) -> None:
        self.state = self.GAME_OVER

    def percent_score(self) -> float:
        if self.total_questions == 0:
            return 0.0
        return round((self.score / self.total_questions) * 100, 1)

    def _ensure_playing(self) -> None:
        if self.state != self.PLAYING:
            raise GameplayError(f"Expected state Playing, got {self.state}")


@dataclass(frozen=True)
class ScoreRecord:
    score: int
    total: int
    timestamp: str

    def __post_init__(self) -> None:
        if isinstance(self.score, bool) or not isinstance(self.score, int) or self.score < 0:
            raise ValueError("score must be a non-negative integer")
        if isinstance(self.total, bool) or not isinstance(self.total, int) or self.total <= 0:
            raise ValueError("total must be a positive integer")
        if self.score > self.total:
            raise ValueError("score cannot be greater than total")

    def percent_score(self) -> float:
        return round((self.score / self.total) * 100, 1)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "total": self.total,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScoreRecord":
        return cls(
            score=int(data["score"]),
            total=int(data["total"]),
            timestamp=str(data.get("timestamp", "")),
        )


class ScoreStore:
    """Persist recent scores to a small JSON file."""

    def __init__(self, path: Path | str = DEFAULT_SCORES_PATH) -> None:
        self.path = Path(path)

    def load(self) -> List[ScoreRecord]:
        if not self.path.exists():
            return []
        with self.path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        if isinstance(payload, dict):
            items = payload.get("scores", [])
        else:
            items = payload
        if not isinstance(items, list):
            return []
        records: List[ScoreRecord] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                records.append(ScoreRecord.from_dict(item))
            except (KeyError, ValueError):
                continue
        return records

    def add(self, score: int, total: int) -> ScoreRecord:
        record = ScoreRecord(
            score=int(score),
            total=int(total),
            timestamp=datetime.now().isoformat(timespec="seconds"),
        )
        records = self.load()
        records.append(record)
        self._save(records)
        return record

    def best(self) -> Optional[ScoreRecord]:
        records = self.load()
        if not records:
            return None
        return max(records, key=lambda record: (record.percent_score(), record.score, record.timestamp))

    def _save(self, records: List[ScoreRecord]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump({"scores": [record.to_dict() for record in records]}, file, indent=2)


def sample_questions() -> List[Question]:
    """Fallback questions used if questions.json cannot be loaded."""
    return [
        Question("sf1", "What is 1/2 + 1/4?", ["3/4", "2/6", "1/8", "2/4"], 0),
        Question("sf2", "Which fraction is equal to 1/2?", ["1/3", "2/4", "2/5", "3/4"], 1),
        Question("sf3", "What is 3/4 - 1/4?", ["1/4", "1", "1/2", "3/8"], 2),
        Question("sf4", "What is 1/3 of 12?", ["4", "3", "6", "9"], 0),
        Question("sf5", "Which fraction is greater than 1/2?", ["1/3", "1/4", "2/5", "3/4"], 3),
        Question("sf6", "What is 2/5 + 1/5?", ["3/10", "3/5", "2/10", "1/5"], 1),
        Question("sf7", "What is 2/3 of 9?", ["6", "3", "5", "7"], 0),
        Question("sf8", "Which fraction is less than 1/2?", ["3/4", "1/3", "2/4", "3/5"], 1),
    ]
