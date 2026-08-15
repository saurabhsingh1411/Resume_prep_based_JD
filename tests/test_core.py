"""Core logic tests — no network, no real API keys."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from app.ingest import clean, parsers
from app.llm.base import LLMError, extract_json
from app.llm.factory import detect_provider
from app.pipeline import estimate_flow, run_generation
from app.render import html_renderer, md_renderer
from app.rewrite.rulebook import load_rulebook
from app.verify import one_page
from app.verify.keyword_coverage import coverage


# ---------------------------------------------------------------------------
# extract_json
# ---------------------------------------------------------------------------
def test_extract_json_fenced():
    raw = 'Sure! Here:\n```json\n{"a": 1}\n```'
    assert extract_json(raw) == {"a": 1}


def test_extract_json_bare():
    assert extract_json('{"a": 1, "b": [1, 2]}') == {"a": 1, "b": [1, 2]}


def test_extract_json_wrapped():
    raw = 'Some text before\n{"x": true}\ntrailing notes'
    assert extract_json(raw) == {"x": True}


def test_extract_json_raises():
    with pytest.raises(LLMError):
        extract_json("no json here")


# ---------------------------------------------------------------------------
# provider detection
# ---------------------------------------------------------------------------
def test_detect_provider():
    assert detect_provider("sk-ant-api03-xxxx") == "anthropic"
    assert detect_provider("sk-1234abcd") == "deepseek"


# ---------------------------------------------------------------------------
# ingest
# ---------------------------------------------------------------------------
def test_clean_normalize():
    assert clean.normalize("a   b\n\n\n\nc") == "a b\n\nc"


def test_cap_length():
    text, truncated = clean.cap_length("hello world", 5)
    assert truncated is True and text == "hello"
    text, truncated = clean.cap_length("hi", 100)
    assert truncated is False


def test_parsers_txt():
    assert parsers.extract_text(b"Python\nSQL", "resume.txt") == "Python\nSQL"


def test_parsers_html():
    html = b"<html><body><h1>Dev</h1><p>Python</p></body></html>"
    text = parsers.extract_text(html, "resume.html")
    assert "Dev" in text and "Python" in text


def test_parsers_docx():
    import io

    from docx import Document

    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Senior Analyst")
    doc.add_paragraph("Built dashboards")
    doc.save(buf)
    text = parsers.extract_text(buf.getvalue(), "resume.docx")
    assert "Senior Analyst" in text and "dashboards" in text


# ---------------------------------------------------------------------------
# rulebook
# ---------------------------------------------------------------------------
def test_rulebook_load():
    rb = load_rulebook("cyber_security")
    assert rb["label"] == "Cyber Security"
    assert "budget" in rb and rb["budget"]["max_lines"] == 45


def test_rulebook_bad_stream():
    with pytest.raises(ValueError):
        load_rulebook("nonsense")


# ---------------------------------------------------------------------------
# keyword coverage
# ---------------------------------------------------------------------------
def test_coverage():
    req = {"must_have": ["Python", "SQL", "Airflow"], "keywords": ["PyTorch"]}
    res = coverage(req, "Built pipelines in Python and SQL using PyTorch models")
    assert res["score"] == 75.0
    assert "Airflow" in res["missing"]


# ---------------------------------------------------------------------------
# one page
# ---------------------------------------------------------------------------
def test_one_page_ok():
    sections = {
        "summary": "Short summary here",
        "skills": "Python SQL",
        "experience": [{"title": "X", "bullets": ["Did a thing", "Did another"]}],
    }
    result = one_page.validate(sections)
    assert result["pass"] is True
    assert result["estimated_lines"] >= 1


# ---------------------------------------------------------------------------
# render
# ---------------------------------------------------------------------------
def test_html_render_escapes():
    sections = {"contact": {"name": "<b>Bob</b>"}, "summary": "A & B"}
    html = html_renderer.render_html(sections)
    assert "&lt;b&gt;" in html
    assert "A &amp; B" in html


def test_md_render():
    sections = {"contact": {"name": "Bob"}, "experience": [{"title": "Dev", "bullets": ["one"]}]}
    md = md_renderer.render_markdown(sections)
    assert "# Bob" in md and "- one" in md


# ---------------------------------------------------------------------------
# estimate (no network)
# ---------------------------------------------------------------------------
def test_estimate_flow():
    est = estimate_flow("Resume text here", "JD text here", "deepseek", role_stream="data_science_genai")
    assert est["provider"] == "deepseek"
    assert len(est["stages"]) == 3
    assert est["total_tokens"] > 0
    assert est["total_cost_usd"] > 0


# ---------------------------------------------------------------------------
# DeepSeek provider (mocked client — no network)
# ---------------------------------------------------------------------------
def _fake_deepseek_client(content=None, reasoning=None, finish="stop"):
    import types
    from unittest.mock import MagicMock

    message = types.SimpleNamespace(
        content=content, reasoning_content=reasoning
    )
    choice = types.SimpleNamespace(message=message, finish_reason=finish)
    resp = types.SimpleNamespace(choices=[choice])

    fake = MagicMock()
    fake.chat.completions.create.return_value = resp
    return fake, resp


def test_deepseek_disables_thinking_and_returns_content():
    from app.llm.deepseek_provider import DeepSeekProvider

    fake, _ = _fake_deepseek_client(content="hello")
    provider = DeepSeekProvider("sk-test", "deepseek-v4-flash")
    provider._client = fake

    out = provider.complete(system="s", user="u", max_tokens=50)
    assert out == "hello"
    _, kwargs = fake.chat.completions.create.call_args
    assert kwargs["extra_body"] == {"thinking": {"type": "disabled"}}


def test_deepseek_falls_back_to_reasoning_content():
    from app.llm.deepseek_provider import DeepSeekProvider

    fake, _ = _fake_deepseek_client(content=None, reasoning="answer in reasoning")
    provider = DeepSeekProvider("sk-test", "deepseek-v4-flash")
    provider._client = fake
    assert provider.complete(system="s", user="u", max_tokens=50) == "answer in reasoning"


def test_deepseek_raises_on_fully_empty():
    from app.llm.base import LLMError
    from app.llm.deepseek_provider import DeepSeekProvider

    fake, _ = _fake_deepseek_client(content=None, reasoning=None)
    provider = DeepSeekProvider("sk-test", "deepseek-v4-flash")
    provider._client = fake
    with pytest.raises(LLMError):
        provider.complete(system="s", user="u", max_tokens=50)


# ---------------------------------------------------------------------------
# full pipeline with a fake provider (no network)
# ---------------------------------------------------------------------------
ANALYZE_JSON = {
    "must_have": ["Python", "SQL"],
    "nice_to_have": ["Docker"],
    "keywords": ["Python", "SQL", "PyTorch"],
    "certifications": [],
    "experience_level": "mid",
    "role_focus": "data engineer",
    "top_buzzwords": ["pipelines"],
}

MATCH_JSON = {
    "matched": ["Python", "SQL"],
    "missing": [{"term": "PyTorch", "reason": "not mentioned"}],
    "suggestions": ["Emphasize the modeling work"],
}

REWRITE_JSON = {
    "contact": {"name": "Ada", "phone": "", "email": "ada@x.com", "location": "", "links": ""},
    "summary": "Data engineer building pipelines",
    "skills": "Python · SQL · Docker",
    "experience": [{"title": "Data Engineer", "company": "Co", "dates": "2021-now", "bullets": ["Built ETL pipelines in Python and SQL."]}],
    "education": "BSc CS",
    "certifications": "",
    "projects": [],
}


class FakeProvider:
    name = "fake"

    def __init__(self, stage: str):
        self.stage = stage

    def complete(self, *, system: str, user: str, max_tokens: int) -> str:
        if "GAP ANALYSIS" in user:
            return json.dumps(REWRITE_JSON)
        if "CANDIDATE RESUME" in user:
            return json.dumps(MATCH_JSON)
        return json.dumps(ANALYZE_JSON)


def fake_factory(stage: str) -> FakeProvider:
    return FakeProvider(stage)


def test_pipeline_end_to_end():
    result = run_generation(
        api_key="sk-test",
        provider="deepseek",
        role_stream="data_science_genai",
        resume_text="Ada builds ETL pipelines in Python and SQL.",
        jd_text="Need a data engineer with Python and SQL.",
        provider_factory=fake_factory,
    )
    assert result["sections"]["contact"]["name"] == "Ada"
    assert "<h1>Ada</h1>" in result["html"]
    assert "Ada" in result["markdown"]
    assert result["coverage"]["covered"] >= 2
    assert result["one_page"]["pass"] is True
    assert result["estimate"]["provider"] == "deepseek"
