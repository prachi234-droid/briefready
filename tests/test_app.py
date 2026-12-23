import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from fastapi.testclient import TestClient
from app import main, rules, verify
from app.schemas import LLMResult

c = TestClient(main.app)
SAMPLE = "Build a modern website quickly"
FULL = "I need a 5-page website for my bakery, without login, but with online ordering. I’ll send the photos. By 15 Jan, budget ₹20,000. WordPress."

def clear_keys(mp):
    for k in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "LLM_PROVIDER"): mp.delenv(k, raising=False)

def post(t): return c.post("/api/analyze", json={"text": t}).json()

def test_vague_request_flags_gaps(monkeypatch):
    clear_keys(monkeypatch)
    d = post(SAMPLE)
    assert d["mode"] == "rules"
    assert {i["quote"] for i in d["items"] if i["label"] == "Unclear"} == {"modern", "quickly"}
    assert {m["category"] for m in d["missing"]} >= {"pages", "features", "budget", "done"}
    assert "To be confirmed" in d["brief"] and "Pages: To be confirmed" in d["brief"]

def test_negation_and_specifics(monkeypatch):
    clear_keys(monkeypatch)
    d = post(FULL)
    vals = [i["value"] for i in d["items"]]
    assert "Excluded: User accounts / login" in vals and "Online ordering" in vals
    assert "pages" not in {m["category"] for m in d["missing"]} and "deadline" not in {m["category"] for m in d["missing"]}

def test_every_quote_exists_in_request(monkeypatch):
    clear_keys(monkeypatch)
    for t in (SAMPLE, FULL):
        for i in post(t)["items"]: assert i["quote"] in t

def test_fabricated_ai_quote_is_rejected(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    fake = LLMResult.model_validate({"items": [
        {"category": "deliverable", "label": "Confirmed", "value": "website", "quote": "Build a modern website"},
        {"category": "pages", "label": "Confirmed", "value": "10 pages", "quote": "ten pages please"}]})
    monkeypatch.setattr(main.llm, "extract", lambda t: fake)
    d = post(SAMPLE)
    assert d["mode"] == "ai" and d["rejected"] == 1
    assert all(i["quote"] in SAMPLE for i in d["items"])
    assert "pages" in {m["category"] for m in d["missing"]}

def test_ai_failure_falls_back_to_rules(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    def boom(t): raise RuntimeError("down")
    monkeypatch.setattr(main.llm, "extract", boom)
    assert post(FULL)["mode"] == "rules"

def test_invalid_ai_output_is_rejected_by_schema():
    import pytest
    with pytest.raises(Exception):
        LLMResult.model_validate({"items": [{"category": "invented", "label": "Confirmed", "value": "x", "quote": "y"}]})

def test_input_limits():
    assert c.post("/api/analyze", json={"text": "hi"}).status_code == 422
    assert c.post("/api/analyze", json={"text": "x" * 9000}).status_code == 422

def test_whitespace_only_difference_is_allowed():
    assert verify.find_exact("Need  a   site", "Need a site") == "Need  a   site"

def test_gemini_response_is_parsed(monkeypatch):
    from app import llm
    monkeypatch.setenv("GEMINI_API_KEY", "x"); monkeypatch.delenv("LLM_PROVIDER", raising=False)
    body = '{"items":[{"category":"deliverable","label":"Confirmed","value":"website","quote":"Build a modern website"}]}'
    class R:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"candidates": [{"content": {"parts": [{"text": "```json\n" + body + "\n```"}]}}]}
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: R())
    assert llm.provider() == "gemini"
    assert llm.extract(SAMPLE).items[0].quote == "Build a modern website"
