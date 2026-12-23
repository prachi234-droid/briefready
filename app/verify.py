import re
from typing import List

def find_exact(text: str, quote: str):
    """Return the quote as it appears in the request, or None. Only whitespace may differ."""
    if quote in text:
        return quote
    pat = r"\s+".join(re.escape(w) for w in quote.split())
    m = re.search(pat, text) if pat else None
    return m.group(0) if m else None

def verify(text: str, items: List[dict]):
    kept, rejected = [], 0
    for it in items:
        q = find_exact(text, it["quote"].strip())
        if q:
            kept.append({**it, "quote": q})
        else:
            rejected += 1          # unsupported point: never shown as Confirmed
    return kept, rejected
