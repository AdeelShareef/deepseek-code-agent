"""Small JSON-backed high-score store for the desktop game."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


class ScoreStore:
    """Persist the best results to a local JSON file.

    Scores are stored as ``{"score": int, "total": int}`` and sorted by
    percentage, then by raw score.  The GUI can use this without any display
    code so it remains fully testable.
    """

    def __init__(self, path: str | Path = "scores.json", limit: int = 5):
        self.path = Path(path)
        self.limit = max(1, limit)

    def load(self) -> list[dict[str, int]]:
        if not self.path.exists():
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (json.JSONDecodeError, OSError):
            return []

        if not isinstance(raw, list):
            return []
        scores: list[dict[str, int]] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            try:
                score = int(item.get("score", -1))
                total = int(item.get("total", -1))
            except (TypeError, ValueError):
                continue
            if score >= 0 and total > 0 and score <= total:
                scores.append({"score": score, "total": total})
        return self._sorted(scores)[: self.limit]

    def add(self, score: int, total: int) -> list[dict[str, int]]:
        """Add a result, persist it, and return the trimmed best scores."""
        if total <= 0 or score < 0 or score > total:
            raise ValueError("Invalid score/total pair")

        scores = self.load()
        scores.append({"score": int(score), "total": int(total)})
        best = self._sorted(scores)[: self.limit]
        self._write(best)
        return best

    def _sorted(self, scores: list[dict[str, int]]) -> list[dict[str, int]]:
        return sorted(
            scores,
            key=lambda item: (item["score"] / item["total"], item["score"]),
            reverse=True,
        )

    def _write(self, scores: list[dict[str, int]]) -> None:
        directory = self.path.parent
        if str(directory) and not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(scores, handle, indent=2)

    def clear(self) -> None:
        if self.path.exists():
            os.remove(self.path)
