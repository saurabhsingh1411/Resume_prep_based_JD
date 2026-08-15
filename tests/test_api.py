"""API wiring tests using FastAPI TestClient (generation is faked)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

FAKE_RESULT = {
    "sections": {"contact": {"name": "Ada"}, "summary": "ok"},
    "html": "<h1>Ada</h1>",
    "markdown": "# Ada",
    "coverage": {"score": 100.0, "covered": 2, "total": 2, "matched": ["a"], "missing": []},
    "one_page": {"pass": True, "estimated_lines": 12, "budget_lines": 45, "notes": "ok"},
    "requirements": {},
    "gaps": {},
    "estimate": {"provider": "deepseek", "total_tokens": 10, "total_cost_usd": 0.001, "stages": []},
    "provider": "deepseek",
    "rewrite_model": "deepseek-v4-flash",
    "warnings": [],
}


def test_health():
    assert client.get("/api/health").json()["status"] == "ok"


def test_index():
    res = client.get("/")
    assert res.status_code == 200
    assert "AI Resume Optimizer" in res.text


def test_generate_requires_key():
    res = client.post(
        "/api/generate",
        data={"role_stream": "data_science_genai", "jd_text": "JD", "api_key": ""},
        files={"resume": ("r.txt", b"resume", "text/plain")},
    )
    assert res.status_code == 400


def test_generate_full_flow(monkeypatch):
    from app import main

    monkeypatch.setattr(main, "run_generation", lambda **kw: FAKE_RESULT)

    res = client.post(
        "/api/generate",
        data={
            "role_stream": "data_science_genai",
            "jd_text": "Need Python and SQL",
            "api_key": "sk-test",
            "provider": "",
        },
        files={"resume": ("r.txt", b"Ada, data engineer, Python, SQL", "text/plain")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["sections"]["contact"]["name"] == "Ada"
    assert body["estimate"]["total_cost_usd"] == 0.001


def test_estimate(monkeypatch):
    from app import main

    monkeypatch.setattr(main, "estimate_flow", lambda *a, **kw: {"provider": "deepseek", "total_tokens": 100, "total_cost_usd": 0.001, "stages": []})

    res = client.post(
        "/api/estimate",
        data={
            "role_stream": "cyber_security",
            "jd_text": "SOC analyst",
            "api_key": "sk-test",
            "provider": "",
        },
        files={"resume": ("r.txt", b"resume text", "text/plain")},
    )
    assert res.status_code == 200
    assert res.json()["total_tokens"] == 100
