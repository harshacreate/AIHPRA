import json
import unittest
from copy import deepcopy
from dataclasses import replace

from aihpra.assess import assess, demo_capture
from aihpra.halluscope import audit, validate_trace


class AssuranceTests(unittest.TestCase):
    def test_imported_site_label_requires_evidence_beyond_a_response(self):
        trace = deepcopy(self.trace)
        trace["claim"]["scope"] = "site"
        trace["evidence"][0]["scope"] = "site"
        self.assertEqual(audit(trace)["judgment"], "out-of-scope")

    def test_external_stylesheet_requires_well_formed_digest_metadata(self):
        import base64

        for token, status in [
            ("garbage", "review"),
            ("sha256-" + base64.b64encode(bytes(32)).decode(), "observed"),
        ]:
            cap = replace(
                demo_capture(),
                body=f'<link rel="stylesheet" href="https://cdn.example/style.css" integrity="{token}">',
            )
            row = next(c for c in assess(cap)["checks"] if c["id"] == "integrity")
            self.assertEqual(row["status"], status)

    def setUp(self):
        self.cap = replace(
            demo_capture(),
            final_url="https://atlas.example/private/alice@example.org?token=secret",
        )
        self.report = assess(self.cap, "sample")
        self.trace = deepcopy(self.report["checks"][0]["trace"])

    def test_graph_resolves_every_finding_and_redacts_location(self):
        report = self.report
        self.assertEqual(report["schema"], "assurance/2")
        nodes = {node["id"] for node in report["graph"]["nodes"]}
        for edge in report["graph"]["edges"]:
            self.assertIn(edge["from"], nodes)
            self.assertIn(edge["to"], nodes)
        self.assertNotIn("alice@", json.dumps(report))
        self.assertNotIn("token=secret", json.dumps(report))
        self.assertEqual(
            len({c["findingId"] for c in report["checks"]}), len(report["checks"])
        )

    def test_multifault_and_context(self):
        trace = self.trace
        trace["retrieved"] = []
        trace["claim"]["scope"] = "site"
        trace["evidence"][0]["truncated"] = True
        result = audit(trace)
        self.assertEqual(result["cause"], "retrieval_gap")
        self.assertTrue(
            {"retrieval_gap", "scope_drift", "truncated"} <= set(result["failures"])
        )
        self.assertEqual(result["judgment"], "out-of-scope")

    def test_conflict_and_bounded_import(self):
        t = self.trace
        t["evidence"].append({**t["evidence"][0], "id": "other", "value": "missing"})
        self.assertEqual(audit(t)["judgment"], "conflicting-evidence")
        t["evidence"][0]["summary"] = "x" * 2049
        self.assertFalse(validate_trace(t))

    def test_comparable_fix_only(self):
        from aihpra.assurance import snapshot, compare

        before = snapshot(self.report)
        fixed = replace(
            self.cap,
            headers=self.cap.headers
            + [("content-security-policy", "default-src 'self'")],
        )
        after = snapshot(assess(fixed, "sample"))
        self.assertEqual(
            next(c for c in compare(before, after)["changes"] if c["control"] == "csp")[
                "state"
            ],
            "improved",
        )
        for bad in [
            replace(fixed, status=404),
            replace(fixed, complete=False),
            replace(fixed, final_url="https://atlas.example/other"),
        ]:
            self.assertFalse(
                any(
                    c["state"] == "improved"
                    for c in compare(before, snapshot(assess(bad, "sample")))["changes"]
                )
            )

    def test_report_only_and_duplicate_headers(self):
        cap = replace(
            self.cap,
            headers=[
                ("content-type", "text/html"),
                ("content-security-policy-report-only", "default-src 'self'"),
                ("x-frame-options", "DENY"),
                ("x-frame-options", "SAMEORIGIN"),
            ],
        )
        checks = {c["id"]: c for c in assess(cap)["checks"]}
        self.assertIn("report-only", checks["csp"]["observation"].lower())
        self.assertEqual(checks["framing"]["status"], "unassessed")
