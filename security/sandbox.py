"""Keeps the agent inside the chosen output directory."""
import os
from pathlib import Path


class SecurityError(Exception):
    pass


def safe_join(root, relative) -> Path:
    root = Path(root).resolve()
    if not relative or str(relative).strip() == "":
        raise SecurityError("Empty path")
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        raise SecurityError(f"Path not allowed: {relative}")
    target = (root / rel).resolve()
    if os.path.commonpath([str(root), str(target)]) != str(root):
        raise SecurityError(f"Path escapes output directory: {relative}")
    return target
