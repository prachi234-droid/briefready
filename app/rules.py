"""Rules file: vague terms, essential decisions, and a fallback extractor used when the AI is unavailable."""
import re

NUM = "one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
MON = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DAY = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
VAGUE = [  # (terms, kind, priority, question)
 ("modern", "style", 7, "What does “modern” mean to you? Please share 2–3 example sites or styles you like."),
 ("simple|clean|minimal", "style", 7, "What should “{t}” mean in practice (fewer pages, fewer features, a plain look)?"),
 ("professional|nice|beautiful|attractive|creative|unique|good[- ]looking|high[- ]quality|great|best", "style", 7, "What would make the result “{t}” for you? Any examples or must-haves?"),
 ("user[- ]friendly|intuitive|easy", "style", 7, "Who will use it, and what should “{t}” mean for them?"),
 ("asap|urgent(?:ly)?|as soon as possible|soon|quickly|quick|fast", "time", 2, "What is the exact date it must be ready by (and is that date firm)? You wrote “{t}”."),
 (r"etc\.?|and so on|a few|some|various|stuff", "scope", 5, "Please list exactly what “{t}” covers, so it can be counted."),
]
CATS = {  # key: (label, priority, question)
 "deliverable": ("Deliverable", 1, "What exactly should be delivered (website, app, store, something else)?"),
 "pages": ("Pages / screens", 1, "How many pages or screens are needed, and which ones?"),
 "deadline": ("Deadline", 2, "What is the deadline, and is it firm?"),
 "done": ("Definition of done", 3, "How will we both know the work is finished and accepted (who approves, what is checked)?"),
 "content": ("Content provided by", 4, "Who will provide the text, images and logo, and by when?"),
 "features": ("Features", 5, "Which features must it have, and which are optional?"),
 "budget": ("Budget", 6, "What is your budget or budget range?"),
 "design": ("Design direction", 7, "Do you have a logo, brand colours or example sites to follow?"),
 "platform": ("Platform / technology", 8, "Is there a platform or technology you need (or must avoid)?"),
 "revisions": ("Revisions", 9, "How many rounds of changes are included?"),
 "hosting": ("Hosting & domain", 10, "Who arranges hosting and the domain name?"),
}
FEAT = {"log ?in|sign[- ]?in|sign[- ]?up|registration": "User accounts / login", "payments?|checkout|pay online": "Payments / checkout",
 "cart|shopping cart": "Shopping cart", r"online order(?:ing|s)?": "Online ordering", "search": "Search", "booking|appointments?": "Booking / appointments",
 "contact form": "Contact form", r"chat(?:bot)?": "Chat", r"admin(?: panel| dashboard)?": "Admin area", "blog": "Blog", "gallery": "Gallery",
 "newsletter": "Newsletter", "upload": "File upload", "reviews?|ratings?": "Reviews / ratings", "filters?": "Filtering",
 "multi-?language": "Multiple languages", "dashboard": "Dashboard", "notifications?": "Notifications"}

def _item(label, cat, value, quote, **kw):
    return {"label": label, "category": cat, "value": value, "quote": re.sub(r"[\s,;:.]+$", "", quote).strip(), **kw}

def vague_items(text):
    out = []
    for terms, kind, pri, q in VAGUE:
        for m in re.finditer(r"\b(?:" + terms + r")(?!\w)", text, re.I):
            out.append(_item("Unclear", kind, f"“{m.group(0)}” is not defined", m.group(0), question=q.replace("{t}", m.group(0).lower()), pri=pri))
    return out

def rule_items(text):
    """Fallback extractor (no AI)."""
    out, D = [], "(?:" + NUM + r"|\d{1,2})"
    def run(rx, fn, flags=re.I):
        for m in re.finditer(rx, text, flags): fn(m)
    run(r"\b(?:build|create|make|design|develop|redesign|set up|need|want|looking for)\s+(?:an?|the|my|our)?\s*(?:[\w’'-]+\s+){0,3}?(?:web ?site|web app|mobile app|app|landing page|online store|e-?commerce(?: site| store)?|store|portal|dashboard|blog|logo|chatbot|platform|plugin|site)\b",
        lambda m: out.append(_item("Confirmed", "deliverable", m.group(0), m.group(0))))
    run(r"\b" + D + r"[ -]pages?\b", lambda m: out.append(_item("Confirmed", "pages", m.group(0), m.group(0))))
    run(r"\bpages?\s*(?:like|such as|:|including)\s*[^.!?\n]+", lambda m: out.append(_item("Confirmed", "pages", m.group(0), m.group(0))))
    for k, name in FEAT.items():
        def f(m, name=name):
            if m.group(1): out.append(_item("Confirmed", "constraint", "Excluded: " + name, m.group(0)))
            else: out.append(_item("Confirmed", "features", name, m.group(0)))
        run(r"\b(?:(no|without|not need(?:ed)?|don’t need|don't need|do not need)\s+(?:an?\s+)?)?(?:" + k + r")\b", f)
    dt = (r"by\s+(?:next\s+)?(?:" + DAY + r"|tomorrow|end of (?:the )?(?:week|month|year)|\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:" + MON + r")[a-z]*(?:\s+\d{4})?|(?:" + MON + r")[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)"
          r"|(?:within|in)\s+(?:" + NUM + r"|\d+|a)\s+(?:days?|weeks?|months?)|deadline(?: is| of)?\s+[^.!?\n]+|next (?:week|month)|tomorrow|tonight")
    run(r"\b(?:" + dt + ")", lambda m: out.append(_item("Confirmed", "deadline", m.group(0), m.group(0))))
    run(r"(?:₹|\$|€|£|\brs\.?|\binr|\busd)\s?\d[\d,.]*\s?(?:k|lakhs?)?|\bbudget (?:is|of)\s+[^.!?\n]+", lambda m: out.append(_item("Confirmed", "budget", m.group(0), m.group(0))))
    run(r"\b(?:i|we|you|client|they)(?:’ll|'ll| will| can| shall)?\s+(?:provide|supply|send|share|write|handle|give|prepare)\s+(?:the\s+|all\s+|my\s+|our\s+)?(?:[\w-]+\s+){0,3}?(?:content|text|copy|images?|photos?|pictures?|logo|branding|data|products|descriptions|domain|hosting|material)\b",
        lambda m: out.append(_item("Confirmed", "content", m.group(0), m.group(0))))
    run(r"\b(wordpress|shopify|react|django|flask|wix|webflow|squarespace|node(?:\.js)?|laravel|php|python|next\.?js|vue|angular|flutter|android|ios|zoho|woocommerce)\b",
        lambda m: out.append(_item("Confirmed", "platform", m.group(0), m.group(0))))
    return out

def missing_decisions(text, items):
    has = lambda c: any(i["label"] == "Confirmed" and i["category"] == c for i in items)
    time_vague = any(i["label"] == "Unclear" and i["category"] in ("time", "deadline") for i in items)
    sig = lambda rx: re.search(rx, text, re.I) is not None
    need = {"deliverable": not has("deliverable"), "pages": not has("pages"), "deadline": not has("deadline") and not time_vague,
      "done": not sig(r"\b(accept|acceptance|approv|sign[- ]?off|done when|complete when|success|go live|launch|tested)"),
      "content": not has("content"), "features": not has("features"), "budget": not has("budget"),
      "design": not sig(r"\b(colou?rs?|brand|logo|fonts?|theme|layout|reference|example sites?|inspir)"),
      "platform": not has("platform"), "revisions": not sig(r"\brevisions?\b|\brounds? of (?:changes|edits)"), "hosting": not sig(r"\b(host|hosting|domain|deploy)")}
    return [{"label": "Missing", "category": k, "value": CATS[k][0] + " not stated", "quote": "", "question": CATS[k][2], "pri": CATS[k][1]} for k, m in need.items() if m]
