import os, time
from collections import defaultdict, deque
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from . import llm, rules, verify as vf, brief as bf
from .schemas import AnalyzeRequest

load_dotenv()
app = FastAPI(title="BriefReady")
STATIC = Path(__file__).parent.parent / "static"
HITS = defaultdict(deque)

def limited(ip, n=20, per=60):
    q, now = HITS[ip], time.time()
    while q and now - q[0] > per: q.popleft()
    q.append(now)
    return len(q) > n

def propose(text):
    """Return (items, mode, error). AI proposes; on any failure fall back to rules."""
    if not llm.available():
        return rules.rule_items(text), "rules", "No API key found. Check that .env exists next to the app folder, is named exactly .env, and restart the server."
    try:
        res = llm.extract(text)
        return [i.model_dump() for i in res.items], "ai", ""
    except Exception as e:
        return rules.rule_items(text), "rules", (type(e).__name__ + ": " + str(e))[:200]

@app.post("/api/analyze")
def analyze(req: AnalyzeRequest, request: Request):
    if limited(request.client.host if request.client else "x"):
        raise HTTPException(429, "Too many requests. Please wait a minute.")
    text = req.text
    items, mode, ai_error = propose(text)
    items, rejected = vf.verify(text, items)                 # exact-quote check
    for v in rules.vague_items(text):                        # vague wording always flagged by rules
        if not any(i["quote"].lower() == v["quote"].lower() and i["label"] == "Unclear" for i in items): items.append(v)
    items, _ = vf.verify(text, items)
    missing = rules.missing_decisions(text, items)
    pri = lambda i: i.get("pri") or rules.CATS.get(i["category"], ("", 5))[1]
    qs = [(pri(i), i["question"]) for i in items if i.get("question")] + [(m["pri"], m["question"]) for m in missing]
    questions = list(dict.fromkeys(q for _, q in sorted(qs, key=lambda x: x[0])))
    brief, chk, qtext = bf.build(text, items, missing, questions)
    return {"mode": mode, "ai_error": ai_error, "rejected": rejected, "items": items, "missing": missing, "brief": brief, "checklist": chk, "questions": qtext}

@app.get("/health")
def health(): return {"ok": True}

app.mount("/static", StaticFiles(directory=STATIC), name="static")
@app.get("/")
def index(): return FileResponse(STATIC / "index.html")
