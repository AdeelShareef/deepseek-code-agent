"""Question model and JSON loader for Space Fractions."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class Question:
    """A single fraction question.

    ``options`` are the original authored options; the game shuffles them at
    runtime so the correct answer is stored as the answer text rather than a
    fixed index.
    """

    prompt: str
    options: tuple[str, ...]
    answer: str
    explanation: str
    question_id: str | None = None

    def get_prompt(self) -> str:
        return self.prompt

    def get_options(self) -> tuple[str, ...]:
        return self.options

    def get_answer(self) -> str:
        return self.answer

    def get_explanation(self) -> str:
        return self.explanation


def _clean_options(raw_options: Iterable[Any]) -> tuple[str, ...]:
    options = tuple(str(item).strip() for item in raw_options)
    if len(options) < 2:
        raise ValueError("A question must have at least two options")
    if len(set(options)) != len(options):
        raise ValueError("Question options must be unique")
    return options


def load_questions(path: str | Path) -> list[Question]:
    """Load questions from a JSON file.

    Expected shape: ``[{"id": "q1", "prompt": "...", "options": [...],
    "answer": "...", "explanation": "..."}, ...]``.
    """
    with open(path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)

    if not isinstance(raw, list):
        raise ValueError("questions.json must contain a JSON array")

    questions: list[Question] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Question {index} must be an object")
        prompt = str(item.get("prompt", "")).strip()
        answer = str(item.get("answer", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        if not prompt or not answer or not explanation:
            raise ValueError(f"Question {index} is missing prompt, answer, or explanation")

        options = _clean_options(item.get("options", []))
        if answer not in options:
            raise ValueError(f"Question {index} answer must be one of its options")

        questions.append(
            Question(
                prompt=prompt,
                options=options,
                answer=answer,
                explanation=explanation,
                question_id=str(item.get("id", f"q{index}")),
            )
        )

    if not questions:
        raise ValueError("questions.json must contain at least one question")
    return questions
