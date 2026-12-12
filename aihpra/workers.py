"""Capability contracts shared by the UI and documentation. Tools are explicit Python calls."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Worker:
    name: str
    consumes: str
    produces: str
    tools: str
    budget: str
    failure: str
    validation: str


def registry():
    assessors = [
        ("Transport", "TLS scheme and HSTS fields"),
        ("Browser policy", "Enforcing/report-only CSP and frame declarations"),
        ("Response hygiene", "MIME and referrer fields"),
        ("Cookie posture", "Repeated cookie fields without values"),
        ("Resource integrity", "Static document references"),
    ]
    result = [
        Worker(
            n,
            "Capture",
            facts,
            "local parser",
            "one capped response per invocation",
            "unassessed observations",
            "test_assessment / test_assurance",
        )
        for n, facts in assessors
    ]
    result.extend(
        [
            Worker(
                "API contract",
                "selected OpenAPI 3 JSON",
                "documented operation counts",
                "JSON parser",
                "64 KiB",
                "invalid input or unresolved reference",
                "test_contracts",
            ),
            Worker(
                "Static hosting configuration",
                "selected netlify.toml and literal route",
                "redacted declaration and optional source locator",
                "tomllib",
                "64 KiB, 128 blocks",
                "unassessed overlap or invalid input",
                "test_capstone.ConfigTests",
            ),
            Worker(
                "Dependency declarations",
                "selected package.json",
                "version declaration counts",
                "JSON parser",
                "64 KiB",
                "invalid or unsupported manifest",
                "test_contracts",
            ),
            Worker(
                "Retrieval and provenance",
                "control query",
                "ranked guidance IDs",
                "BM25",
                "13 passages; top 3",
                "empty retrieved set",
                "benchmark retrieval queries",
            ),
            Worker(
                "Evidence verifier",
                "atomic claim, cited observations",
                "value, citation and scope comparisons",
                "structured verifier; optional ONNX",
                "32 structured observations or 4 bounded NLI premises",
                "insufficient evidence or unavailable adapter",
                "test_assurance / test_replay",
            ),
            Worker(
                "Counterevidence critic",
                "observations sharing route and capture",
                "conflict IDs, stale, truncated or normative evidence",
                "local predicates",
                "32 observations",
                "unresolved judgment",
                "test_assurance / test_workspace2",
            ),
            Worker(
                "Adjudicator",
                "structured diagnostics",
                "judgment and dependencies",
                "ordered decision policy",
                "one bounded trace",
                "insufficient evidence",
                "controlled mutation suite",
            ),
            Worker(
                "Remediation and regression",
                "finding, reviewed template, prior and current snapshot",
                "proposal and per-control changes",
                "versioned templates and comparison rules",
                "nine controls per response",
                "incomparable or unassessed",
                "test_workspace2",
            ),
        ]
    )
    return [asdict(w) for w in result]
