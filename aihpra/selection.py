"""Optional neural challenge on an explicit projection of typed evidence."""

from .halluscope import DOCS, audit
from .replay import replay


def sentence(record):
    name = DOCS[record["control"]]["title"]
    status = {
        "present": "was observed",
        "missing": "was absent",
        "unknown": "could not be determined",
    }[record["value"]]
    scope = "across the site" if record["scope"] == "site" else "on this response"
    return f"{name} {status} {scope}."


def language_input(trace):
    rows = trace["evidence"]
    matches = [i for i, e in enumerate(rows) if e["id"] == trace["claim"]["citation"]]
    if len(matches) != 1 or not 1 <= len(rows) <= 4:
        return None
    return {
        "claim": sentence(trace["claim"]),
        "passages": [sentence(e) for e in rows],
        "citation": matches[0],
    }


def neural_judgment(result):
    if result is None:
        return "unavailable"
    if result["cause"] == "conflicting_context":
        return "conflicting-evidence"
    return (
        result["verdict"]
        if result["verdict"] != "unresolved"
        else "insufficient-evidence"
    )


def combine(structured, neural):
    if structured["judgment"] != "supported":
        return structured["judgment"]
    if neural_judgment(neural) == "supported":
        return "supported"
    return "insufficient-evidence"


def combined_replay(trace):
    structured = audit(trace)
    data = language_input(trace)
    result = replay(data) if data else None
    decision = combine(structured, result)
    return {
        "judgment": decision,
        "release": "release" if decision == "supported" else "withhold",
        "structured": structured,
        "neural": result,
        "projection": data,
        "scope": "NLI reads rendered typed values. Metadata checks and runtime observation remain separate.",
    }
