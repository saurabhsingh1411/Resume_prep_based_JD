"""All prompt templates live here so token budgets stay visible and tunable.

Every function returns (system, user) for a single LLM call.
"""
import json
from typing import Any


def analyze_system(rulebook: dict) -> str:
    kw = rulebook.get("keywords", {})
    core = ", ".join(kw.get("core", [])[:20])
    frameworks = ", ".join(kw.get("frameworks", [])[:12])
    certs = ", ".join(kw.get("certifications", [])[:12])
    return f"""You are an expert {rulebook.get('label', 'tech')} recruiter and ATS keyword analyst.

Extract the hiring requirements from the Job Description (JD).

Rules:
- Only list requirements explicitly or strongly implied by the JD.
- must_have: core skills/tech the role requires. Max 15 items.
- nice_to_have: preferred but optional skills/tech. Max 10 items.
- keywords: high-visibility ATS terms this resume should contain (use the stream's core
  keywords that the JD actually references, plus JD-specific terms). Max 25 items.
  Use exact vendor/tool names (e.g. "Splunk", "PyTorch", "KQL").
- certifications: certifications mentioned or strongly implied. Max 8 items.
- experience_level: one short phrase, e.g. "3-5 years, SOC analyst".
- role_focus: one short phrase, e.g. "blue-team SOC analyst" or "LLM/RAG engineer".
- top_buzzwords: up to 10 distinctive phrases from the JD an ATS would screen for.

Useful context for this stream ({rulebook.get('label')}):
Core keywords: {core}
Frameworks: {frameworks}
Common certifications: {certs}

Respond with ONLY valid JSON matching this schema (no markdown, no commentary):
{{"must_have": [...], "nice_to_have": [...], "keywords": [...], "certifications": [...],
  "experience_level": "...", "role_focus": "...", "top_buzzwords": [...]}}"""


def analyze_user(jd_text: str) -> str:
    return f"JOB DESCRIPTION:\n\n{jd_text}"


def match_system() -> str:
    return """You are a senior technical recruiter running a gap analysis between a candidate's resume and a job's requirements.

Compare the candidate's resume against the job requirements and report:

- matched: items from must_have + keywords that the resume clearly supports
  (skill, tool, or experience explicitly present).
- missing: must-have skills/keywords NOT supported by the resume. For each give:
  {"term": "...", "reason": "one short line on why it is missing"}.
- suggestions: up to 6 concrete, honest ways to re-frame EXISTING resume content
  to better cover the requirements. NEVER suggest fabricating experience, employers,
  dates, or skills. Prefer rewording, reordering, or adding detail that is truly present.

Respond with ONLY valid JSON matching this schema (no markdown, no commentary):
{"matched": [...], "missing": [{"term": "...", "reason": "..."}], "suggestions": [...]}"""


def match_user(resume_text: str, requirements: dict) -> str:
    req = json.dumps(requirements, indent=2)
    return f"CANDIDATE RESUME:\n\n{resume_text}\n\nJOB REQUIREMENTS:\n{req}"


def rewrite_system(rulebook: dict, budget: dict[str, Any]) -> str:
    kw = rulebook.get("keywords", {})
    core = ", ".join(kw.get("core", []))
    tools = ", ".join(kw.get("tools", []))
    verbs = ", ".join(kw.get("action_verbs", []))
    section_order = ", ".join(rulebook.get("section_order", []))
    return f"""You are an elite resume writer and ATS optimization expert for the **{rulebook.get('label')}** stream.

Rewrite the candidate's resume into a ONE-PAGE, ATS-optimized resume tailored to the given JD.

HARD RULES:
1. ONE PAGE. Strict budget: contact 1 line · summary <= {budget['summary_words']} words ·
   skills 2 lines · experience <= {budget['experience_roles']} roles with <= {budget['bullets_per_role']}
   bullets each of <= {budget['bullet_words']} words.
2. INTEGRITY: You may re-word, re-order, re-prioritize, and re-frame ONLY facts present in the
   source resume. NEVER invent employers, roles, dates, projects, certifications, or skills.
3. Embed JD keywords naturally — especially the must_have and keywords lists. Do not keyword-stuff.
4. Use strong action verbs (e.g. {verbs}).
5. {rulebook.get('achievement_template', '')}
6. Section order: {section_order}.
7. Standard single-column headings only. ATS-safe. No tables, no images.

High-visibility terms for this stream: {core}. Relevant tools: {tools}.

Produce the resume as JSON with this exact schema:
{{"contact": {{"name": "", "phone": "", "email": "", "location": "", "links": ""}},
 "summary": "",
 "skills": "",
 "experience": [{{"title": "", "company": "", "dates": "", "bullets": ["..."]}}],
 "education": "",
 "certifications": "",
 "projects": [{{"name": "", "role": "", "bullets": ["..."]}}]}}

Respond with ONLY valid JSON. No markdown, no commentary, no preamble."""


def rewrite_user(
    resume_text: str,
    requirements: dict,
    gaps: dict,
    constraints: str,
) -> str:
    parts = [
        f"CANDIDATE RESUME:\n\n{resume_text}",
        f"\n\nJOB REQUIREMENTS (from JD analysis):\n{json.dumps(requirements, indent=2)}",
        f"\n\nGAP ANALYSIS:\n{json.dumps(gaps, indent=2)}",
    ]
    if constraints and constraints.strip():
        parts.append(
            "\n\nUSER OUTPUT CONSTRAINTS (follow strictly; still respect the "
            f"one-page and integrity rules):\n{constraints.strip()}"
        )
    return "\n".join(parts)
