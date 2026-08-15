"""Provider protocol, shared JSON extraction, and the common error type."""
import json
import re
from typing import Any, Protocol


class LLMError(Exception):
    """Raised for provider failures and unparseable model output."""


class LLMProvider(Protocol):
    """Minimal interface both providers implement.

    json output is negotiated via the prompt; this layer stays provider-agnostic.
    """

    name: str

    def complete(self, *, system: str, user: str, max_tokens: int) -> str:
        """Return the model's text completion for a single user turn."""
        ...


_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> dict[str, Any]:
    """Robustly parse a JSON object out of a model response.

    Tries: fenced block -> raw text -> outermost {...} span.
    Raises LLMError if nothing parses.
    """
    text = (text or "").strip()
    candidates: list[str] = []

    m = _FENCE_RE.search(text)
    if m:
        candidates.append(m.group(1).strip())
    candidates.append(text)

    for cand in candidates:
        try:
            return json.loads(cand)
        except json.JSONDecodeError:
            pass

    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise LLMError("Model did not return valid JSON.")
