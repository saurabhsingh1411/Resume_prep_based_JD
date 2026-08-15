# Project: AI Resume Optimizer (Tailored to JD + Role Stream)

**Version:** 0.1 (Design / Plan)
**Date:** 2026-08-15
**Status:** Planning — implementation starts after this design is approved

---

## 1. What this project does (in one paragraph)

A deployable web app where a job-seeker uploads their **resume**, pastes/attaches a **Job Description (JD)**, picks a **role stream** (`Cyber Security` | `Data Science / Gen AI`), optionally sets **output constraints**, and enters their own **LLM API key** (Anthropic **or** DeepSeek — auto-detected). The app produces a **one-page, ATS-optimized resume** tailored to that specific JD, using an internal optimization rulebook per role stream. Output is delivered as **HTML** (primary) and optionally **PDF** / **Markdown**. Token consumption is deliberately controlled at every stage.

---

## 2. Inputs & Outputs

### 2.1 Inputs
| # | Input | Type | Required | Notes |
|---|-------|------|----------|-------|
| 1 | **User's resume** | File upload: `PDF`, `DOCX`, `TXT`, `MD`, `HTML` | Yes | Text extracted locally; content length capped with a warning |
| 2 | **Role stream** | Dropdown | Yes | `Cyber Security` OR `Data Science / Gen AI` (extensible later) |
| 3 | **JD** | Textarea **or** file (`PDF`/`DOCX`/`TXT`) | Yes | Length capped (e.g. 8 000 chars) with a warning |
| 4 | **Output constraints** (optional) | Textarea | No | e.g. "emphasize X", "keep it strictly 1 page", "don't mention Y", "target UK style" |
| 5 | **API key** | Text field (password) + provider auto-detect | Yes | `sk-ant-…` → Anthropic; `sk-…` (non `sk-ant`) → DeepSeek. **BYOK — never persisted** |
| 6 | Output format | Radio | No | `HTML` (default) / `PDF` / `Markdown` |

### 2.2 Outputs
- **Optimized one-page resume** in the chosen format.
- **ATS Keyword Coverage report** — what % of JD must-have keywords appear in the final resume, plus which are missing.
- **One-page validation result** — PASS/FAIL with estimated length; user can re-generate.

---

## 3. Architecture — the 6-stage pipeline

```
 [1 Ingest]      [2 Analyze]       [3 Match]        [4 Rewrite]        [5 Verify]      [6 Render]
  resume text ──▶ JD structure ───▶ gap list ──────▶ one-page resume ─▶ coverage +     ─▶ HTML / PDF / MD
  JD text        (LLM Call 1)      (LLM Call 2)     (LLM Call 3)        length check      download
                                                                    (mostly in code)
```

### Stage 1 — Ingest (no LLM, pure Python)
- Extract text: `PyMuPDF` (PDF) · `python-docx` (DOCX) · plain read (TXT/MD) · `BeautifulSoup` (HTML).
- Normalize: collapse whitespace, strip headers/footers junk, decode entities.
- Enforce input caps with clear warnings (truncate only if user accepts).

### Stage 2 — Analyze (LLM Call 1: JD → structured requirements)
- Input: JD text + role stream.
- Output: **structured JSON** (small schema, validated):
  - `must_have` skills/tech (list, max ~15)
  - `nice_to_have` (max ~10)
  - `keywords` (high-visibility ATS terms, max ~25)
  - `certifications` (max ~8)
  - `experience_level`, `role_focus` (e.g. "blue-team SOC", "GenAI RAG engineer"), `top_buzzwords`
- Model tier: **cheap model** (Claude Haiku 4.5 / DeepSeek-chat). Streaming.
- Uses Anthropic **prompt caching** on the rulebook prefix (cheap on repeat runs).

### Stage 3 — Match (LLM Call 2: gap analysis)
- Input: resume text + Stage-2 JSON.
- Output: `matched`, `missing` (skills asked for but not evidenced), `suggestions` (how to frame existing experience to cover gaps **without inventing facts**).
- Model tier: cheap model. Compact prompt — no full JD re-sent (only the Stage-2 JSON).

### Stage 4 — Rewrite (LLM Call 3: the one-page resume)
- Inputs: resume text + Stage-2 JSON + Stage-3 gap list + user constraints + **role rulebook**.
- Output: **structured sections JSON** (contact, summary, skills, experience, education, certs) with strict per-section budget (see §5.2).
- Model tier: **strong model** (Claude Opus 5 default; DeepSeek-chat / deepseek-reasoner). Highest `max_tokens` of all calls.
- **Integrity rule (hard):** may only re-frame and re-order facts present in the original resume — never fabricate experience, employers, dates, or skills not evidenced.
- `max_tokens` tuned (~3 000–4 000) and the prompt forbids preamble/drafting noise.

### Stage 5 — Verify (mostly deterministic, ~zero LLM tokens)
- **Keyword coverage:** code-level matching of JD `must_have`/`keywords` against the final resume text → % and missing list. (No LLM needed → token saving.)
- **One-page check:** estimate rendered length from the structured output (font/budget table) → PASS/FAIL.
- Optional tiny LLM pass (Haiku) only if a semantic check is requested (off by default).

### Stage 6 — Render
- **HTML:** clean, single-column, ATS-safe template (standard headings `Experience`, `Skills`, etc.; no text-in-images, no multi-column CSS). Downloadable `.html`.
- **PDF:** generated from the same HTML via **WeasyPrint** (deployment note: needs `libpango`-type system libs on Linux; if unavailable, app falls back gracefully to a "open in browser → Print to PDF" hint).
- **Markdown:** simple serialization of the sections JSON.

---

## 4. LLM provider layer (Dual-provider)

### 4.1 Provider abstraction
One interface, two implementations, auto-selected by key prefix:

```python
class LLMProvider(Protocol):
    def complete(self, system: str, user: str, *, max_tokens: int,
                 json_schema: dict | None = None) -> str: ...
```

- **`AnthropicProvider`** — official `anthropic` SDK.
  - Models: analyze/match → `claude-haiku-4-5` or `claude-sonnet-5`; rewrite → `claude-opus-5` (config-switchable to `claude-sonnet-5` for cost).
  - **Prompt caching** on the stable system prefix (role rulebook) → repeat runs within 5 min are ~90% cheaper on that prefix.
  - Structured intermediate output via `output_config.format` (JSON schema).
- **`DeepSeekProvider`** — `openai` SDK pointed at `https://api.deepseek.com` (DeepSeek is OpenAI-compatible).
  - Model: **`deepseek-v4-flash`** (the legacy `deepseek-chat` / `deepseek-reasoner` names were deprecated on 2026-07-24 and now map to this one model).
  - "Thinking mode" (a.k.a. the old `deepseek-reasoner`) is the same model with CoT enabled — generates more output tokens, so it is only an opt-in for the rewrite stage.
  - DeepSeek offers automatic context caching (≥1,024-token prefix match, ~50× cheaper) on its side — no client work needed.

> **Note on "Anthropic supports DeepSeek":** Anthropic's *platform* routes to some third-party models in certain surfaces, but it is **not** the reliable way to call DeepSeek from a custom app. The robust design (used here) is a provider abstraction: DeepSeek is called through its **own** OpenAI-compatible API. The tool works with either key and doesn't depend on Anthropic routing DeepSeek traffic.

### 4.2 Model & cost defaults (config-driven, per-stage)
| Stage | Claude (Anthropic) | DeepSeek | Cost profile |
|---|---|---|---|
| 1 Ingest | — (no LLM) | — | free |
| 2 Analyze | `claude-haiku-4-5` | `deepseek-v4-flash` | cheapest |
| 3 Match | `claude-haiku-4-5` | `deepseek-v4-flash` | cheapest |
| 4 Rewrite | `claude-opus-5` (default) / `claude-sonnet-5` (economy) | `deepseek-v4-flash` (optional: thinking mode) | highest |
| 5 Verify | none (deterministic) | none | free |

---

## 5. The internal optimization rulebook (the "secret sauce")

### 5.1 What each role-stream rulebook contains
Files: `app/knowledge/cybersecurity.yaml` and `app/knowledge/data_science_genai.yaml`.

| Category | Cyber Security examples | Data Science / Gen AI examples |
|---|---|---|
| **High-visibility keywords** (ATS-screened) | SOC, SIEM (Splunk/QRadar), EDR, MITRE ATT&CK, NIST CSF, OWASP, threat hunting, incident response, pen-testing, IAM, zero trust | Python, SQL, ML, deep learning, NLP, LLM, RAG, MLOps, ETL, data pipelines, feature engineering, evaluation |
| **Tools & platforms** | Splunk, Wireshark, Burp Suite, Nessus, CrowdStrike, Azure Sentinel, KQL | scikit-learn, PyTorch, TensorFlow, Spark, Airflow, dbt, Docker, cloud (AWS/GCP/Azure), LangChain |
| **Certifications (high visibility)** | CISSP, CEH, OSCP, Security+, CISM | TensorFlow cert, AWS ML Specialty, Databricks, none-required (note) |
| **Frameworks / methodologies** | NIST 800-53, ISO 27001, MITRE ATT&CK, CIS Benchmarks | CRISP-DM, MLOps lifecycle, Agile, experiment tracking |
| **Action verbs** | Hardened, detected, remediated, mitigated, monitored, audited | Built, deployed, optimized, automated, evaluated, shipped |
| **Section ordering guidance** | Summary → Core Competencies → Certifications → Experience → Education (certs high) | Summary → Skills → Experience (project-impact heavy) → Education → Projects |
| **Achievement template** | "Action verb + tool + measurable outcome (detection rate, MTTR, risk reduction)" | "Action verb + tech stack + quantified impact (latency, accuracy, cost, users)" |

### 5.2 One-page budget (enforced in prompt + code)
| Section | Budget |
|---|---|
| Contact | 1 line |
| Summary | 2–3 lines (≤ 60 words) |
| Skills | 2 lines, keyword-dense |
| Experience | ≤ 3 roles, ≤ 4 bullets each, ≤ 20 words/bullet |
| Education / Certs | 1–2 lines each |
| Font/margins (render) | 10–11pt, 0.5" margins |

### 5.3 Integrity & ethics guardrails (built-in)
- **No fabrication.** The rewrite may re-frame, re-order, and re-word only facts present in the source resume.
- Gaps are surfaced honestly: missing skills are reported, never invented.
- Optional user-constraint field is the only place a user can ask for emphasis/shortening — still fact-bound.

---

## 6. Token-consumption control (design requirement)

| Lever | How |
|---|---|
| **Cheap model for analysis** | Stages 2–3 on Haiku / deepseek-chat; only Stage 4 uses the strong model |
| **No redundant context** | Stage 3 & 4 receive the *Stage-2 JSON*, not the raw JD again |
| **Prompt caching (Anthropic)** | Stable system prefix (rulebook) marked `cache_control: ephemeral` |
| **Tight `max_tokens`** | Analyze ~1 000 · Match ~800 · Rewrite ~3 000–4 000 (with streaming so no timeout) |
| **Deterministic verification** | Keyword coverage + length check in code — zero LLM tokens |
| **Input caps** | Resume ≤ ~12 000 chars, JD ≤ ~8 000 chars (warn, allow override) |
| **Structured JSON outputs** | Prevents rambling; schema-validated |
| **Token budget meter (UI)** | `count_tokens` estimate shown before each generation; optional "economy mode" (Haiku/sonnet + deepseek-chat rewrite) |
| **Streaming everywhere** | Lower perceived latency; avoids request timeouts on long outputs |

---

## 7. Web app & deployment

### 7.1 App (Streamlit)
- `streamlit run app/main.py`
- Pages: one screen — form on the left (inputs + key), results on the right (preview, download buttons, coverage report).
- API key held in `st.session_state` only — **never** written to disk, DB, logs, or any third party other than the provider. Cleared on session end. Redacted in any logging.
- No user data persisted server-side (privacy-friendly BYOK model).

### 7.2 Deployment options
| Option | Where | Notes |
|---|---|---|
| **Streamlit Community Cloud** | Free tier | Easiest; auto-deploys from GitHub. App stays running on request. |
| **Hugging Face Spaces** | Free/paid | Good for sharing; Dockerfile template included. |
| **Docker + VPS** | Self-hosted | `deploy/Dockerfile` (Python slim + WeasyPrint system libs). |

- BYOK means **you do not provision or pay for API keys** — each end-user enters their own. Great for sharing without cost risk.
- Add optional admin-rate-limiting / key-pool mode only in a later version (see roadmap).

---

## 8. Project structure

```
Resume_prep_based_JD/
├── project.md                 # this design doc
├── README.md                  # user + deploy instructions
├── requirements.txt
├── .env.example               # optional defaults (no real keys)
├── .streamlit/config.toml
├── app/
│   ├── main.py                # Streamlit entry point
│   ├── config.py              # per-stage model map, caps, budget table
│   ├── ingest/
│   │   ├── parsers.py         # PDF/DOCX/TXT/MD/HTML text extraction
│   │   └── clean.py           # normalization + length caps
│   ├── llm/
│   │   ├── base.py            # LLMProvider protocol + errors
│   │   ├── anthropic_provider.py
│   │   ├── deepseek_provider.py
│   │   └── factory.py         # key-prefix auto-detect
│   ├── analysis/
│   │   ├── jd_analysis.py     # Stage 2 (Call 1)
│   │   ├── gap_analysis.py    # Stage 3 (Call 2)
│   │   └── prompts.py         # ALL prompt templates in one place (token tuning)
│   ├── rewrite/
│   │   ├── resume_builder.py  # Stage 4 (Call 3)
│   │   └── rulebook.py        # loads role YAML rulebooks
│   ├── verify/
│   │   ├── keyword_coverage.py# ATS score (deterministic)
│   │   └── one_page.py        # budget/length check
│   ├── render/
│   │   ├── html_renderer.py
│   │   ├── css.py             # single-column ATS-safe CSS
│   │   ├── pdf_renderer.py    # WeasyPrint (graceful fallback)
│   │   └── md_renderer.py
│   └── knowledge/
│       ├── cybersecurity.yaml
│       └── data_science_genai.yaml
├── tests/
│   ├── test_parsers.py
│   ├── test_coverage.py
│   ├── test_one_page.py
│   └── test_prompts.py        # smoke tests with mock provider
└── deploy/
    ├── Dockerfile
    └── README-deploy.md
```

---

## 9. Tech stack (Python)

| Concern | Library |
|---|---|
| Web UI | `streamlit` |
| Anthropic API | `anthropic` (official SDK) |
| DeepSeek (OpenAI-compatible) | `openai` |
| PDF text extraction | `PyMuPDF` (`pymupdf`) |
| DOCX text extraction | `python-docx` |
| HTML text extraction | `beautifulsoup4` |
| Structured outputs (Anthropic) | `output_config.format` (JSON schema) |
| HTML → PDF | `weasyprint` (optional, best-effort) |
| Config / rulebooks | `pyyaml` |

---

## 10. Roadmap / milestones

| Phase | Scope | Exit criteria |
|---|---|---|
| **P1 — Core MVP** | Ingest, provider layer, Stages 2–5, HTML + Markdown render, Streamlit UI | Resume in → 1-page HTML + coverage report out, both providers |
| **P2 — Polish** | PDF (WeasyPrint + Docker), token budget meter, caching verified, error handling, tests green | All 3 formats; run < ~15s; repeat run shows cache savings |
| **P3 — Deploy** | Docker image, Streamlit Cloud / HF Spaces setup, deploy docs, privacy note | Anyone with a key can use it from the public URL |
| **P4 — Extend** | More role streams, admin key-pool mode, multi-page CV variant, ATS-simulator preview | Config-driven new rulebooks without code changes |

---

## 11. Open decisions (to confirm before/at P1)

1. **Rewrite model default** — `claude-opus-5` (best quality) vs `claude-sonnet-5` (economy default) with opus as a toggle? *Default proposed: Sonnet for analyze/match, Opus for rewrite, economy toggle.*
2. **PDF on first release** — ship P1 with HTML+Markdown and add PDF in P2 (avoids WeasyPrint sys-lib issues on day one). OK?
3. **JD as upload too** — in scope for P1 (file + textarea both). Confirm.
4. **ATS-safe styling** — strict single-column, no icons/columns. Acceptable given "ATS success" is the priority over visual flair?

---

## 12. Risks & mitigations

| Risk | Mitigation |
|---|---|
| LLM fabricates experience | Hard prompt rule + review step; no-fabrication test cases |
| ATS parses HTML poorly | Single-column standard headings, no images-of-text; HTML kept simple |
| Key leaks / logged | BYOK session-only storage, redacted logs, no DB |
| Cost spikes | Per-stage model tiers, caching, token meter, economy mode |
| WeasyPrint system deps on shared hosting | PDF optional w/ graceful fallback; Docker pins the libs |
| Long/truncated inputs degrade quality | Caps + warnings, keep full text only if user opts in |
