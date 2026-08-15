"""Central configuration: model map, input caps, cost rates, one-page budget.

Everything token/cost related lives here so it can be tuned in one place.
"""
import os
from typing import Any

# Override the DeepSeek model id if your account/deployment needs a different one
# (e.g. DEEPSEEK_MODEL=deepseek-chat). deepseek-v4-flash is the current default.
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

# Per-stage model defaults by provider.
# Anthropic "economy": analysis/matching on Haiku 4.5, rewrite on Sonnet 5.
MODELS: dict[str, dict[str, str]] = {
    "anthropic": {
        "analyze": "claude-haiku-4-5",
        "match": "claude-haiku-4-5",
        "rewrite": "claude-sonnet-5",
    },
    "deepseek": {
        "analyze": DEEPSEEK_MODEL,
        "match": DEEPSEEK_MODEL,
        "rewrite": DEEPSEEK_MODEL,
    },
}

# Cost rates: (USD per 1M input tokens, USD per 1M output tokens).
# Anthropic rewrite row is Sonnet 5 standard pricing. (Intro $2/$10 runs to 2026-08-31;
# we quote standard to stay conservative.)
RATES: dict[str, dict[str, tuple[float, float]]] = {
    "anthropic": {
        "analyze": (1.00, 5.00),
        "match": (1.00, 5.00),
        "rewrite": (3.00, 15.00),
    },
    "deepseek": {
        "analyze": (0.14, 0.28),
        "match": (0.14, 0.28),
        "rewrite": (0.14, 0.28),
    },
}

# Rough per-stage OUTPUT token budget used for the pre-run cost estimate.
OUTPUT_TOKEN_ESTIMATES: dict[str, int] = {
    "analyze": 700,
    "match": 600,
    "rewrite": 1_800,
}

# Hard caps on parsed inputs (characters).
RESUME_MAX_CHARS = 12_000
JD_MAX_CHARS = 8_000

# max_tokens per stage (kept tight to control cost / latency).
MAX_TOKENS: dict[str, int] = {
    "analyze": 1_200,
    "match": 900,
    "rewrite": 3_600,
}

# One-page budget — used in prompts AND in the deterministic length check.
ONE_PAGE_BUDGET: dict[str, Any] = {
    "max_lines": 45,       # approximate rendered lines on Letter/A4 @ ~10pt
    "summary_words": 60,
    "experience_roles": 3,
    "bullets_per_role": 4,
    "bullet_words": 22,
}

ROLE_STREAMS = ("cyber_security", "data_science_genai")

TOKEN_ESTIMATE_CHARS_PER_TOKEN = 4.0


def est_tokens(text: str) -> int:
    """Rough char->token estimate (chars / 4), floor 1."""
    return max(1, int(len(text or "") / TOKEN_ESTIMATE_CHARS_PER_TOKEN))
