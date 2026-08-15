"""End-to-end orchestration: estimate, then run the 3-LLM-call pipeline."""
from __future__ import annotations

from typing import Any

from . import config
from .analysis import prompts
from .analysis.gap_analysis import gap_analysis
from .analysis.jd_analysis import analyze_jd
from .llm.factory import build_provider, detect_provider
from .render import html_renderer, md_renderer
from .rewrite.resume_builder import build_resume
from .rewrite.rulebook import load_rulebook
from .verify import one_page
from .verify.keyword_coverage import coverage


def estimate_flow(
    resume_text: str,
    jd_text: str,
    provider_name: str,
    constraints: str = "",
    role_stream: str = "data_science_genai",
) -> dict[str, Any]:
    """Cheap pre-run estimate of tokens and cost. No LLM calls."""
    rulebook = load_rulebook(role_stream)
    budget = rulebook.get("budget", config.ONE_PAGE_BUDGET)

    # Estimate the prompt sizes we WOULD send (mirrors pipeline.py calls).
    stage_input: dict[str, int] = {}
    stage_input["analyze"] = (
        config.est_tokens(prompts.analyze_system(rulebook))
        + config.est_tokens(jd_text)
    )
    req_placeholder = '{"must_have": [], "nice_to_have": [], "keywords": [], "certifications": [], "experience_level": "", "role_focus": "", "top_buzzwords": []}'
    stage_input["match"] = (
        config.est_tokens(prompts.match_system())
        + config.est_tokens(resume_text)
        + config.est_tokens(req_placeholder)
    )
    stage_input["rewrite"] = (
        config.est_tokens(prompts.rewrite_system(rulebook, budget))
        + config.est_tokens(resume_text)
        + config.est_tokens(req_placeholder)
        + config.est_tokens(constraints or "")
    )

    stages: list[dict[str, Any]] = []
    total_in = total_out = 0
    total_cost = 0.0
    for stage in ("analyze", "match", "rewrite"):
        in_tok = stage_input[stage]
        out_tok = config.OUTPUT_TOKEN_ESTIMATES[stage]
        rate_in, rate_out = config.RATES[provider_name][stage]
        cost = in_tok / 1_000_000 * rate_in + out_tok / 1_000_000 * rate_out
        total_in += in_tok
        total_out += out_tok
        total_cost += cost
        stages.append(
            {
                "stage": stage,
                "model": config.MODELS[provider_name][stage],
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "cost_usd": round(cost, 5),
            }
        )

    return {
        "provider": provider_name,
        "stages": stages,
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "total_tokens": total_in + total_out,
        "total_cost_usd": round(total_cost, 5),
        "currency": "USD",
    }


def run_generation(
    *,
    api_key: str,
    provider: str | None,
    role_stream: str,
    resume_text: str,
    jd_text: str,
    constraints: str = "",
    provider_factory: Any = None,
) -> dict[str, Any]:
    """Run the pipeline.

    provider_factory(stage) -> LLMProvider is used in tests to inject a fake;
    when omitted, real providers are built from the API key.
    """
    rulebook = load_rulebook(role_stream)

    def make(stage: str):
        if provider_factory is not None:
            return provider_factory(stage)
        return build_provider(api_key, provider, stage)

    p_analyze = make("analyze")
    requirements = analyze_jd(p_analyze, rulebook, jd_text)

    p_match = make("match")
    gaps = gap_analysis(p_match, resume_text, requirements)

    p_rewrite = make("rewrite")
    sections = build_resume(p_rewrite, rulebook, resume_text, requirements, gaps, constraints)

    resolved_provider = (provider or detect_provider(api_key)).lower()
    resume_plain = html_renderer.sections_to_text(sections)
    est = estimate_flow(
        resume_text, jd_text, resolved_provider, constraints, role_stream
    )

    return {
        "sections": sections,
        "html": html_renderer.render_html(sections),
        "markdown": md_renderer.render_markdown(sections),
        "coverage": coverage(requirements, resume_plain),
        "one_page": one_page.validate(sections),
        "requirements": requirements,
        "gaps": gaps,
        "estimate": est,
        "provider": resolved_provider,
        "rewrite_model": config.MODELS[resolved_provider]["rewrite"],
    }
