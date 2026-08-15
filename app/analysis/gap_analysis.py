"""Stage 3 — resume vs requirements gap analysis (LLM Call 2)."""
from .. import config
from ..llm.base import LLMProvider, extract_json
from . import prompts


def gap_analysis(provider: LLMProvider, resume_text: str, requirements: dict) -> dict:
    system = prompts.match_system()
    user = prompts.match_user(resume_text, requirements)
    raw = provider.complete(
        system=system, user=user, max_tokens=config.MAX_TOKENS["match"]
    )
    return extract_json(raw)
