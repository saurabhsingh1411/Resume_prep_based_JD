"""FastAPI application — serves the UI and the generate/estimate endpoints.

Security notes:
- API keys are BYOK: they travel in the request body, are used only to call the
  LLM provider, and are never stored, logged, or sent anywhere else.
"""
import traceback
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from . import config
from .ingest import clean, parsers
from .llm.base import LLMError
from .llm.factory import detect_provider
from .pipeline import estimate_flow, run_generation

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="AI Resume Optimizer", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/.well-known/appspecific/com.chrome.devtools.json")
def chrome_devtools_probe() -> Response:
    """Chrome/Edge DevTools probes this path when DevTools is open.

    It's harmless noise; return 204 so it doesn't clutter the logs.
    """
    return Response(status_code=204)


def _parse_inputs(
    resume_file: UploadFile,
    jd_text: str,
    jd_file: UploadFile | None,
) -> tuple[str, str, bool, bool]:
    resume_raw = resume_file.file.read()
    resume_text = clean.normalize(
        parsers.extract_text(resume_raw, resume_file.filename or "resume.txt")
    )
    resume_text, resume_truncated = clean.cap_length(
        resume_text, config.RESUME_MAX_CHARS
    )

    if jd_file is not None and jd_file.filename:
        jd_raw = jd_file.file.read()
        jd_text = clean.normalize(
            parsers.extract_text(jd_raw, jd_file.filename)
        )
    jd_text, jd_truncated = clean.cap_length(jd_text or "", config.JD_MAX_CHARS)

    return resume_text, jd_text, resume_truncated, jd_truncated


def _validate(resume_text: str, jd_text: str) -> None:
    if not resume_text.strip():
        raise HTTPException(
            400,
            "Could not extract text from the resume. Try a PDF, DOCX, or TXT file.",
        )
    if not jd_text.strip():
        raise HTTPException(
            400, "Please provide the Job Description (paste text or upload a file)."
        )


@app.post("/api/estimate")
def estimate(
    resume: UploadFile = File(...),
    role_stream: str = Form(""),
    jd_text: str = Form(""),
    jd_file: UploadFile | None = File(None),
    constraints: str = Form(""),
    api_key: str = Form(""),
    provider: str = Form(""),
):
    if not api_key.strip():
        raise HTTPException(400, "Please enter an API key to estimate cost.")
    provider_name = (provider or detect_provider(api_key.strip())).lower()
    if provider_name not in config.MODELS:
        raise HTTPException(400, f"Unknown provider: {provider!r}")

    resume_text, jd_text, r_trunc, j_trunc = _parse_inputs(resume, jd_text, jd_file)
    _validate(resume_text, jd_text)

    result = estimate_flow(resume_text, jd_text, provider_name, constraints, role_stream)
    result["warnings"] = []
    if r_trunc:
        result["warnings"].append("Resume was long and has been truncated.")
    if j_trunc:
        result["warnings"].append("JD was long and has been truncated.")
    return result


@app.post("/api/generate")
def generate(
    resume: UploadFile = File(...),
    role_stream: str = Form(""),
    jd_text: str = Form(""),
    jd_file: UploadFile | None = File(None),
    constraints: str = Form(""),
    api_key: str = Form(""),
    provider: str = Form(""),
):
    if not api_key.strip():
        raise HTTPException(400, "Please enter your API key.")
    try:
        resume_text, jd_text, r_trunc, j_trunc = _parse_inputs(
            resume, jd_text, jd_file
        )
        _validate(resume_text, jd_text)

        result = run_generation(
            api_key=api_key.strip(),
            provider=provider or None,
            role_stream=role_stream,
            resume_text=resume_text,
            jd_text=jd_text,
            constraints=constraints,
        )
        result["warnings"] = []
        if r_trunc:
            result["warnings"].append("Resume was long and has been truncated.")
        if j_trunc:
            result["warnings"].append("JD was long and has been truncated.")
        return result
    except LLMError as e:
        raise HTTPException(502, f"LLM provider error: {e}") from e
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except Exception:  # never leak internals or the API key
        traceback.print_exc()
        raise HTTPException(500, "Something went wrong. Please try again.") from None
