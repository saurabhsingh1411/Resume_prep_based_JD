"""Deterministic one-page length check — zero LLM tokens."""
from typing import Any

from .. import config


def _walk(value: Any, words: list[int]) -> None:
    if isinstance(value, str):
        words[0] += len(value.split())
    elif isinstance(value, list):
        for item in value:
            _walk(item, words)
    elif isinstance(value, dict):
        for v in value.values():
            _walk(v, words)


def _count_bullets(value: Any, count: list[int]) -> None:
    if isinstance(value, list):
        count[0] += len(value)
        for item in value:
            _count_bullets(item, count)
    elif isinstance(value, dict):
        for v in value.values():
            _count_bullets(v, count)
    elif isinstance(value, str):
        count[0] += value.count("\n")


def estimate_lines(sections: dict) -> int:
    words = [0]
    bullets = [0]
    _walk(sections, words)
    _count_bullets(sections, bullets)
    # ~11 words fit per rendered line at ~10pt; each bullet adds a line.
    return max(1, int(words[0] / 11) + bullets[0])


def validate(sections: dict) -> dict:
    budget = config.ONE_PAGE_BUDGET
    lines = estimate_lines(sections)
    ok = lines <= budget["max_lines"]
    return {
        "pass": ok,
        "estimated_lines": lines,
        "budget_lines": budget["max_lines"],
        "notes": (
            "Fits on one page."
            if ok
            else "Over budget — consider trimming bullets or the summary."
        ),
    }
