import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from aihpra.sap_audit import summarize, render


def event(number, category="audit.security-events", time="2026-12-01T10:00:00Z"):
    return {
        "UUID": f"00000000-0000-4000-8000-{number:012d}",
        "Category": category,
        "Time": time,
        "User": "private-user",
        "Message": "private-message",
    }


class SapAuditTests(unittest.TestCase):
    def test_counts_unique_events_and_omits_personal_fields(self):
        first = event(1)
        report = summarize([first, first, event(2, "audit.configuration.change")])
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["duplicates"], 1)
        self.assertEqual(report["categories"]["audit.configuration"], 1)
        self.assertIn("audit.data-access", report["unobserved"])
        self.assertNotIn("private", json.dumps(report))

    def test_rejects_ambiguous_or_invalid_records(self):
        for records in [
            [event(1), event(1, "audit.data-access")],
            [event(1, "unknown")],
            [event(1, time="2026-12-01T10:00:00")],
            [{"Category": "audit.security-events", "Time": "2026-12-01T10:00:00Z"}],
        ]:
            with self.subTest(records=records), self.assertRaises(ValueError):
                summarize(records)

    def test_normalizes_time_and_renders_german(self):
        report = summarize([event(1, time="2026-12-01T11:00:00+01:00")])
        self.assertEqual(report["first"], "2026-12-01T10:00:00Z")
        self.assertIn("Audit-Nachweis", render(report, "de"))

    def test_cli_reads_export_and_fails_cleanly_on_invalid_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.json"
            path.write_text(json.dumps([event(1)]), encoding="utf-8")
            command = [sys.executable, "-m", "aihpra.sap_audit", str(path), "--format", "json"]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["total"], 1)
            path.write_text("{}", encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
