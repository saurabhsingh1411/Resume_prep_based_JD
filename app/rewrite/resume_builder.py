"""Stage 4 — the one-page rewrite (LLM Call 3)."""
from .. import config
from ..analysis import prompts
from ..llm.base import LLMProvider, extract_json


def build_resume(
    provider: LLMProvider,
    rulebook: dict,
    resume_text: str,
    requirements: dict,
    gaps: dict,
    constraints: str,
) -> dict:
    system = prompts.rewrite_system(rulebook, rulebook.get("budget", config.ONE_PAGE_BUDGET))
    user = prompts.rewrite_user(resume_text, requirements, gaps, constraints)
    raw = provider.complete(
        system=system, user=user, max_tokens=config.MAX_TOKENS["rewrite"]
    )
    return extract_json(raw)
