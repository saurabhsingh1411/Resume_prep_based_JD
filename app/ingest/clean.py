"""Text normalization and length capping."""
import re


def normalize(text: str) -> str:
    text = re.sub(r"[ \t ]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def cap_length(text: str, max_chars: int) -> tuple[str, bool]:
    """Truncate to max_chars. Returns (text, was_truncated)."""
    truncated = len(text) > max_chars
    return (text[:max_chars], truncated) if truncated else (text, False)
