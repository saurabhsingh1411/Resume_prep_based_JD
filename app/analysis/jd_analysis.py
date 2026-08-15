"""Stage 2 — JD -> structured requirements (LLM Call 1)."""
from .. import config
from ..llm.base import LLMProvider, extract_json
from . import prompts


def analyze_jd(provider: LLMProvider, rulebook: dict, jd_text: str) -> dict:
    system = prompts.analyze_system(rulebook)
    user = prompts.analyze_user(jd_text)
    raw = provider.complete(
        system=system, user=user, max_tokens=config.MAX_TOKENS["analyze"]
    )
    return extract_json(raw)
