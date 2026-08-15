"""Deterministic ATS keyword coverage — zero LLM tokens."""
import re
from typing import Iterable


def _dedupe(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        key = it.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(it.strip())
    return out


def _term_pattern(term: str) -> re.Pattern:
    return re.compile(
        r"(?<![a-z0-9])" + re.escape(term.strip().lower()) + r"(?![a-z0-9])"
    )


def coverage(requirements: dict, resume_text: str) -> dict:
    """% of JD must-have + keyword terms present in the final resume text."""
    must_have = [t for t in requirements.get("must_have", []) if isinstance(t, str)]
    keywords = [t for t in requirements.get("keywords", []) if isinstance(t, str)]
    target = _dedupe(must_have + keywords)

    text = (resume_text or "").lower()
    matched: list[str] = []
    for term in target:
        if _term_pattern(term).search(text):
            matched.append(term)
    matched_set = set(t.lower() for t in matched)
    missing = [t for t in target if t.lower() not in matched_set]

    total = len(target)
    score = round(100.0 * len(matched) / total, 1) if total else 100.0
    return {
        "score": score,
        "covered": len(matched),
        "total": total,
        "matched": matched,
        "missing": missing,
    }
