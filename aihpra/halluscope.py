"""Lexical retrieval, constrained claim generation, and evidence replay."""

import hashlib
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = json.loads((ROOT / "research/corpus.json").read_text())
DOCS = {doc["id"]: doc for doc in CORPUS}
TOKENS = {
    doc["id"]: Counter(
        re.findall(
            r"[a-z0-9]+",
            (doc["id"] + " " + doc["terms"] + " " + doc["passage"]).lower(),
        )
    )
    for doc in CORPUS
}
AVG = sum(sum(c.values()) for c in TOKENS.values()) / len(TOKENS)


LENGTH_FACTOR = {
    key: 1.2 * (0.25 + 0.75 * sum(counts.values()) / AVG)
    for key, counts in TOKENS.items()
}
FREQUENCY = Counter(term for counts in TOKENS.values() for term in counts)
WEIGHTS = {
    term: math.log1p((len(CORPUS) - df + 0.5) / (df + 0.5))
    for term, df in FREQUENCY.items()
}


@lru_cache(maxsize=256)
def rank_guidance(terms: tuple[str, ...]) -> tuple[str, ...]:
    """Cache corpus vocabulary and document IDs only. Ties keep corpus order."""
    scores = {}
    for key, counts in TOKENS.items():
        score = sum(
            WEIGHTS[term] * counts[term] * 2.2 / (counts[term] + LENGTH_FACTOR[key])
            for term in terms if term in counts
        )
        if score > 0:
            scores[key] = score
    return tuple(sorted(scores, key=scores.__getitem__, reverse=True))


def retrieve(query, limit=3):
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    terms = tuple(sorted(words.intersection(WEIGHTS)))
    return [DOCS[key] for key in rank_guidance(terms)[:limit]]



def fingerprint(trace, cause=None):
    c = trace["claim"]
    cited = next((e for e in trace["evidence"] if e["id"] == c["citation"]), {})
    features = [
        "hs-1",
        cause or classify(trace),
        c["control"],
        c["value"],
        c["scope"],
        cited.get("value"),
    ]
    return (
        "HS-"
        + hashlib.sha256(json.dumps(features, separators=(",", ":")).encode())
        .hexdigest()[:12]
        .upper()
    )


def classify(trace):
    c = trace["claim"]
    if c["control"] not in trace["retrieved"]:
        return "retrieval_gap"
    cited = [e for e in trace["evidence"] if e["id"] == c["citation"]]
    if len(cited) != 1 or cited[0]["control"] != c["control"]:
        return "citation_drift"
    e = cited[0]
    if e["scope"] != c["scope"]:
        return "scope_drift"
    if e["value"] == "unknown" or c["value"] == "unknown":
        return "insufficient_evidence"
    if e["value"] != c["value"]:
        return "contradiction"
    return "grounded"


EXPLANATIONS = {
    "grounded": (
        "supported",
        "The cited observation agrees with the claim’s control, scope and value.",
    ),
    "retrieval_gap": (
        "unresolved",
        "The retrieved context omits the reference for this control.",
    ),
    "citation_drift": (
        "unresolved",
        "The citation does not resolve to a unique observation for this control.",
    ),
    "scope_drift": (
        "unresolved",
        "The claim extends beyond the scope of its cited observation.",
    ),
    "insufficient_evidence": (
        "unresolved",
        "The trace does not contain a determinate value for this claim.",
    ),
    "contradiction": (
        "contradicted",
        "The cited observation records a different value from the claim.",
    ),
}


def diagnose(trace, disabled=()):
    """Return observable defects. Unresolvable citations prevent value comparison."""
    c = trace["claim"]
    rows = trace["evidence"]
    failures = []
    if c["control"] not in trace["retrieved"]:
        failures.append("retrieval_gap")
    cited = [e for e in rows if e["id"] == c["citation"]]
    valid = len(cited) == 1 and cited[0]["control"] == c["control"]
    if "citation" in disabled and rows:
        cited = cited[:1] or rows[:1]
        valid = True
    if not valid:
        failures.append("citation_drift")
    identities = Counter(e["id"] for e in rows)
    compatible = [
        e
        for e in rows
        if e["control"] == c["control"]
        and identities[e["id"]] == 1
        and e.get("kind", "observation") == "observation"
    ]
    if c["scope"] == "site" and "scope" not in disabled:
        failures.append("scope_drift")
    if valid:
        e = cited[0]
        truncated = bool(e.get("truncated")) and "critic" not in disabled
        if e.get("coverage") == "inapplicable" or (e.get("coverage") == "unassessed" and not truncated):
            failures.append(
                "inapplicable"
                if e["coverage"] == "inapplicable"
                else "insufficient_evidence"
            )
        if (
            (
                trace.get("schema") == "trace/2"
                or any(k in row for row in (c, e) for k in ("route", "capture"))
            )
            and "context" not in disabled
            and any(not row.get(k) for row in (c, e) for k in ("route", "capture"))
        ):
            failures.append("missing_context")
        if e.get("kind", "observation") != "observation":
            failures.append("guidance_only")
        if "scope" not in disabled and (
            c["scope"] != e["scope"]
            or (c.get("route") and e.get("route") and c["route"] != e["route"])
        ):
            failures.append("scope_drift")
        if (
            "critic" not in disabled
            and "context" not in disabled
            and c.get("capture")
            and e.get("capture")
            and c["capture"] != e["capture"]
        ):
            failures.append("stale_context")
        if truncated:
            failures.append("truncated")
        if not {
            "scope_drift",
            "guidance_only",
            "stale_context",
            "truncated",
            "missing_context",
            "inapplicable",
            "insufficient_evidence",
        }.intersection(failures):
            if "unknown" in (e["value"], c["value"]):
                failures.append("insufficient_evidence")
            elif e["value"] != c["value"]:
                failures.append("contradiction")
    comparable = [
        e
        for e in compatible
        if e["scope"] == c["scope"]
        and e.get("route") == c.get("route")
        and e.get("capture") == c.get("capture")
        and e.get("coverage", "assessed") == "assessed"
        and (
            trace.get("schema") != "trace/2"
            or all(e.get(k) for k in ("route", "capture"))
        )
        and not e.get("truncated")
        and e["value"] != "unknown"
    ]
    conflict = (
        "conflict" not in disabled
        and "critic" not in disabled
        and len({e["value"] for e in comparable}) > 1
    )
    if conflict:
        failures.append("conflicting_evidence")
    return list(dict.fromkeys(failures)), [
        e["id"] for e in comparable
    ] if conflict else []


def audit(trace, *, disabled=()):
    failures, conflicting = diagnose(trace, disabled)
    cause = classify(trace)
    if failures and cause not in failures:
        cause = failures[0]
    if not failures:
        cause = "grounded"
    if "scope_drift" in failures or "stale_context" in failures:
        judgment = "out-of-scope"
    elif conflicting:
        judgment = "conflicting-evidence"
    elif any(f != "contradiction" for f in failures):
        judgment = "insufficient-evidence"
    elif failures:
        judgment = "contradicted"
    else:
        judgment = "supported"
    verdict = judgment if judgment in ("supported", "contradicted") else "unresolved"
    descriptions = {
        **{k: v[1] for k, v in EXPLANATIONS.items()},
        "missing_context": "The v2 observation lacks a route or capture identity.",
        "inapplicable": "The control is inapplicable to this observation.",
        "guidance_only": "A recommendation cannot establish the measured value.",
        "truncated": "The cited evidence was truncated. Its available prefix cannot establish this claim.",
        "stale_context": "The observation and claim refer to different captures.",
        "conflicting_evidence": "Comparable observations record incompatible values.",
    }
    reason = (
        " ".join(descriptions[k] for k in failures)
        if failures
        else descriptions["grounded"]
    )
    return {
        "cause": cause,
        "verdict": verdict,
        "reason": reason,
        "judgment": judgment,
        "release": "release" if judgment == "supported" else "withhold",
        "unevaluable": (
            ["observation identity", "capture", "value"]
            if "citation_drift" in failures
            else ["value"]
            if {
                "scope_drift",
                "stale_context",
                "truncated",
                "guidance_only",
                "insufficient_evidence",
                "inapplicable",
                "missing_context",
            }.intersection(failures)
            else []
        ),
        "failures": failures,
        "conflictingIds": conflicting,
        "patternVersion": "hs-2",
        "diagnostics": [{"code": k, "reason": descriptions[k]} for k in failures],
        "dependencies": "Value comparison requires a unique citation to the claimed control.",
        "pattern": "HS2-"
        + hashlib.sha256(
            json.dumps([trace["claim"]["control"], sorted(failures)]).encode()
        ).hexdigest()[:16],
        "fingerprint": fingerprint(trace, cause),
        "challenge": DOCS[trace["claim"]["control"]]["caveat"],
    }


def validate_trace(trace):
    if not isinstance(trace, dict) or trace.get("schema", "trace/1") not in (
        "trace/1",
        "trace/2",
    ):
        return False
    c, es, ds = (trace.get(k) for k in ("claim", "evidence", "retrieved"))

    def valid(row, reference):
        return (
            isinstance(row, dict)
            and isinstance(row.get("control"), str)
            and row["control"] in DOCS
            and row.get("value") in ("present", "missing", "unknown")
            and row.get("scope") in ("response", "site")
            and isinstance(row.get(reference), str)
            and 0 < len(row[reference]) <= 64
            and isinstance(row.get("summary", ""), str)
            and len(row.get("summary", "")) <= 2048
            and all(
                k not in row or isinstance(row[k], str) and 0 < len(row[k]) <= 80
                for k in ("route", "capture")
            )
            and row.get("kind", "observation") in ("observation", "guidance")
            and row.get("coverage", "assessed")
            in ("assessed", "inapplicable", "unassessed")
            and type(row.get("truncated", False)) is bool
        )

    return (
        valid(c, "citation")
        and isinstance(es, list)
        and len(es) <= 32
        and all(valid(e, "id") for e in es)
        and isinstance(ds, list)
        and len(ds) <= 16
        and all(isinstance(d, str) and d in DOCS for d in ds)
    )
