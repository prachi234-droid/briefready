# BriefReady (Round 2)
Paste a project request, get a draft brief: Confirmed / Unclear / Missing points with quotes, the original request highlighted, a deliverables checklist and prioritised client questions. Brief, checklist and questions are editable and copyable.

## Run locally
```
pip install -r requirements.txt
cp .env.example .env        # then edit .env and paste your GEMINI_API_KEY (optional)
uvicorn app.main:app --reload
```
Open http://localhost:8000 (Python 3.9 or newer recommended; 3.8 also works). Tests: `pytest`

Without an API key the app still works using rule-based extraction (the page says so).

## Deploy (Render)
New Web Service from this repo (`render.yaml` is included). Add `GEMINI_API_KEY` as an environment variable.

## Architecture
`static/index.html` -> `POST /api/analyze` -> `llm.py` (AI proposes points and quotes) -> Pydantic schema check -> `verify.py` (exact-quote check; unsupported points discarded) -> `rules.py` (vague terms, 11 essential decisions, fallback extractor) -> `brief.py` (brief built from confirmed quotes only).

Decisions: Python/FastAPI for a small typed API; Pydantic rejects malformed AI output; code, not the model, decides what counts as Confirmed; the API key stays on the server; pasted text is not logged or stored; input limit 8000 characters; 20 requests per minute per IP.

## Services and disclosure
Google Gemini API (free tier) for extraction; Anthropic API supported as an optional paid alternative. FastAPI, Pydantic, uvicorn, pytest. Code written with AI assistance (Claude).

## Round 3 improvements
1. Unused-text view  2. Client reply update  3. Stronger AI verification and an evaluation set of 15 hand-marked requests
