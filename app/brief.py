from .rules import CATS

def build(text, items, missing, questions):
    conf = lambda c: list(dict.fromkeys(i["quote"] for i in items if i["label"] == "Confirmed" and i["category"] == c))
    field = lambda name, c: f"{name}: " + ("; ".join(f"“{q}”" for q in conf(c)) or "To be confirmed")
    feats = list(dict.fromkeys(i["value"] for i in items if i["category"] == "features" and i["label"] == "Confirmed"))
    unclear = list(dict.fromkeys(i["quote"].lower() for i in items if i["label"] == "Unclear"))
    cons = [i["value"] for i in items if i["category"] == "constraint" and i["label"] == "Confirmed"]
    brief = ["PROJECT BRIEF (DRAFT)", "", "Original request:", "“" + text.strip() + "”", "", "CONFIRMED (quoted from the request)",
      field("Deliverable", "deliverable"), field("Pages", "pages"), "Features: " + ("; ".join(feats) or "To be confirmed"),
      field("Deadline", "deadline"), field("Budget", "budget"), field("Content provided by", "content"), field("Platform", "platform")]
    if cons: brief.append("Constraints: " + "; ".join(cons))
    brief += ["", "UNCLEAR (needs the client’s answer)", "\n".join(f"- “{u}”" for u in unclear) or "- None flagged", "", "TO BE CONFIRMED"]
    brief += [f"- {CATS[m['category']][0]}: To be confirmed" for m in missing]
    chk = ["DELIVERABLES CHECKLIST", ""] + [f"[ ] {q}" for q in conf("deliverable") + conf("pages")] + [f"[ ] Feature: {f}" for f in feats]
    chk += [f"[ ] {CATS[m['category']][0]}: To be confirmed" for m in missing if m["category"] in ("deliverable", "pages", "features", "content", "design", "hosting")]
    qs = ["QUESTIONS FOR THE CLIENT (most important first)", ""] + [f"{n}. {q}" for n, q in enumerate(questions, 1)]
    return "\n".join(brief), "\n".join(chk), "\n".join(qs)
