"""Offline summaries of SAP BTP-style audit exports. Never connects to SAP."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

CATEGORIES = (
    "audit.security-events",
    "audit.configuration",
    "audit.data-access",
    "audit.data-modification",
)
MAX_BYTES = 1_048_576
MAX_EVENTS = 10_000


def timestamp(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError("Time must be an ISO 8601 timestamp with an offset.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError("Time must be an ISO 8601 timestamp with an offset.") from None


def summarize(records):
    if not isinstance(records, list) or len(records) > MAX_EVENTS:
        raise ValueError("Expected a JSON array of at most 10,000 events.")
    seen = {}
    duplicates = 0
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each event must be an object.")
        try:
            raw_id = record.get("UUID")
            if not isinstance(raw_id, str) or len(raw_id) > 36:
                raise ValueError
            event_id = UUID(raw_id)
        except ValueError:
            raise ValueError("Each event needs a valid UUID.") from None
        category = record.get("Category")
        if not isinstance(category, str) or len(category) > 120:
            raise ValueError("Invalid audit category.")
        base = next(
            (c for c in CATEGORIES if category == c or category.startswith(c + ".")),
            None,
        )
        if base is None:
            raise ValueError("Unrecognized audit category.")
        time = timestamp(record.get("Time"))
        metadata = (category, time)
        if event_id in seen:
            if seen[event_id] != metadata:
                raise ValueError("Conflicting metadata for the same UUID.")
            duplicates += 1
        else:
            seen[event_id] = metadata

    counts = dict.fromkeys(CATEGORIES, 0)
    times = []
    for category, time in seen.values():
        base = next(c for c in CATEGORIES if category == c or category.startswith(c + "."))
        counts[base] += 1
        times.append(time)

    def utc(time):
        return time.isoformat().replace("+00:00", "Z")

    return {
        "total": len(seen),
        "duplicates": duplicates,
        "first": utc(min(times)) if times else None,
        "last": utc(max(times)) if times else None,
        "categories": counts,
        "unobserved": [category for category, count in counts.items() if not count],
    }


def render(report, language="en"):
    if language not in ("en", "de"):
        raise ValueError("Unsupported language.")
    labels = (
        ("Audit-Nachweis", "Eindeutige Ereignisse", "Duplikate", "Zeitraum (UTC)",
         "Kategorien", "Nicht beobachtet", "Fehlende Kategorien belegen keine Compliance-Verletzung.")
        if language == "de" else
        ("Audit evidence", "Unique events", "Duplicates", "Period (UTC)",
         "Categories", "Unobserved", "Unobserved categories do not establish a compliance failure.")
    )
    title, total, dupes, period, categories, missing, note = labels
    lines = [
        title,
        f"{total} {report['total']}",
        f"{dupes} {report['duplicates']}",
        f"{period} {report['first'] or '—'} – {report['last'] or '—'}",
        categories,
        *(f"  {name} {count}" for name, count in report["categories"].items()),
        f"{missing} {', '.join(report['unobserved']) or '—'}",
        note,
    ]
    return "\n".join(lines)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON keys are not allowed.")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="Local JSON array of audit events")
    parser.add_argument("--language", choices=("en", "de"), default="en")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    try:
        with args.export.open("rb") as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Export exceeds 1 MiB.")
        records = json.loads(raw, object_pairs_hook=unique_keys)
        report = summarize(records)
    except (OSError, ValueError, RecursionError) as error:
        # Do not echo event contents or local file paths.
        message = str(error) if isinstance(error, ValueError) else "Cannot read export."
        if isinstance(error, (json.JSONDecodeError, UnicodeError, RecursionError)):
            message = "Invalid or excessively nested JSON."
        parser.exit(2, f"Error: {message}\n")
    print(json.dumps(report, indent=2) if args.format == "json" else render(report, args.language))
    return 0


if __name__ == "__main__":
    sys.exit(main())
