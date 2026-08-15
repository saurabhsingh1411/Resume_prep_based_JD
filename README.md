# AI Resume Optimizer

A deployable web app that turns **your resume + a job description + a role stream** into a **one-page, ATS-optimized resume** — using either **Claude (Anthropic)** or **DeepSeek**, whichever API key the user provides.

- **One-page, ATS-friendly output** — single-column, standard headings, keyword-embedded.
- **Role-stream rulebooks** — `Cyber Security` and `Data Science / Gen AI` keyword packs that drive what gets prioritized.
- **Integrity-safe** — the model may re-frame and re-order *only facts present in your original resume*. It never invents experience.
- **BYOK** — each user enters their own API key. It is used for that one request and never stored or logged.
- **Token-conscious** — cheap models for analysis, prompt caching, tight token caps, and a deterministic (free) verification step.

---

## How it works (3 LLM calls + free verification)

```
resume + JD  →  1) JD analysis   →  2) gap analysis  →  3) one-page rewrite  →  ATS coverage + length check
                (Haiku/DS-V4)       (Haiku/DS-V4)       (Sonnet 5 / DS-V4)      (deterministic, free)
```

Outputs: **HTML** preview + download, **Markdown**, and **Print / Save-as-PDF** (via the browser, keeping the PDF text-selectable for ATS).

---

## Run locally

```bash
# 1. Create a virtualenv and install
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash / cmd)
# .venv/bin/activate                 # macOS / Linux
pip install -r requirements.txt

# 2. Start the app
uvicorn app.main:app --reload --port 8000

# 3. Open
#    http://localhost:8000
```

### Run the tests

```bash
pip install -r requirements.txt
pytest -q
```

All tests run offline — no API key or network needed.

---

## Models & cost

| Stage | Anthropic | DeepSeek |
|---|---|---|
| JD analysis | `claude-haiku-4-5` | `deepseek-v4-flash` |
| Gap analysis | `claude-haiku-4-5` | `deepseek-v4-flash` |
| One-page rewrite | `claude-sonnet-5` | `deepseek-v4-flash` |

Typical one-flow cost (mid-size resume + JD):
- **Anthropic (Sonnet-economy): ~$0.05–0.06**
- **DeepSeek: ~$0.003** (~0.3 US cents)

You can tune models, token caps, input caps, and cost rates in `app/config.py`.

> **DeepSeek thinking mode:** `deepseek-v4-flash` defaults to **thinking mode**, which
> returns answers in `reasoning_content` and can leave `content` empty. The app disables
> thinking (`thinking: disabled`) for direct, token-cheap answers. If your account needs
> a different model id, set `DEEPSEEK_MODEL` (e.g. `deepseek-chat`) — see `.env.example`.

---

## Deploy — Render (free tier, recommended)

1. Push this repo to **GitHub**.
2. Go to [render.com](https://render.com) → **New → Blueprint** → connect the repo.
3. Render reads `render.yaml` automatically and starts a **free web service**.
   - Free services **sleep after 15 min idle** and cold-start (~1 min) on the next visit — fine for occasional use.
4. Your URL is `https://ai-resume-optimizer.onrender.com` (adjust the name in `render.yaml`).

Manual alternative: **New → Web Service** → runtime `Python 3` → build `pip install -r requirements.txt` → start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

---

## Deploy — Hugging Face Spaces (free alternative)

1. Create a **Docker** Space at [huggingface.co/new-space](https://huggingface.co/new-space).
2. Push this repo (it already contains a `Dockerfile` that serves on port **7860**).
3. Open the Space URL — done.

---

## Deploy — anywhere else (VPS / Railway / Fly.io)

Anything that runs a Python web service works. Start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Point a reverse proxy / platform port at it. No database, no static host needed — the frontend is served by FastAPI itself.

---

## Privacy & security

- **API keys are never stored.** They travel only in the HTTPS request, are used to call the LLM provider, and are discarded.
- **No user data is persisted** — no database, no logs of resume contents.
- The app is designed so you (the deployer) **do not provision or pay for keys** — each visitor brings their own.
- If you deploy behind a public URL, use HTTPS (Render/HF provide it automatically).

---

## Project layout

```
app/
  main.py            FastAPI routes (/, /api/estimate, /api/generate, /api/health)
  config.py          models, token caps, cost rates, one-page budget
  pipeline.py        end-to-end orchestration + cost estimation
  ingest/            PDF/DOCX/HTML/TXT text extraction (local, free)
  llm/               provider abstraction: anthropic + deepseek + auto-detect
  analysis/          JD analysis + gap analysis prompts/stages
  rewrite/           one-page rewrite + role rulebook loader
  verify/            deterministic ATS keyword coverage + one-page check
  render/            HTML / Markdown renderers + ATS-safe CSS
  knowledge/         role-stream rulebooks (cybersecurity, data_science_genai)
  static/            frontend (index.html, style.css, app.js)
tests/               offline unit + API tests (no keys needed)
render.yaml          Render blueprint
Dockerfile           Docker deployment (HF Spaces ready)
```

---

## Extending

- **Add a role stream:** add `app/knowledge/<stream>.yaml` (copy an existing one), add the id to `config.ROLE_STREAMS`, and add an option in `app/static/index.html`.
- **Change models / budgets:** edit `app/config.py`.
- **Tune the prompts:** everything lives in `app/analysis/prompts.py`.
