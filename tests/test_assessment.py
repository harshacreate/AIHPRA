import unittest
from unittest.mock import patch
from aihpra.assess import assess, demo_capture, Capture
from aihpra.collect import public_addresses, parse_target, collect, InputError
from aihpra.halluscope import audit, retrieve, fingerprint
from aihpra.web import app


class AssessmentTests(unittest.TestCase):
    def test_demo_uses_live_path(self):
        report = assess(demo_capture(), "sample")
        self.assertEqual(len(report["agents"]), 5)
        self.assertEqual(len(report["checks"]), 9)
        self.assertTrue(
            all(
                c["audit"]["verdict"] == "supported"
                for c in report["checks"]
                if c["status"] != "unassessed"
            )
        )
        self.assertNotIn("demo-secret", str(report))
        self.assertGreater(sum(c["status"] == "review" for c in report["checks"]), 0)

    def test_non_html_and_partial_absence_abstain(self):
        for media, complete in [("application/json", True), ("text/html", False)]:
            c = Capture(
                "https://example.org", 200, [("Content-Type", media)], "", complete, 0
            )
            checks = {r["id"]: r for r in assess(c)["checks"]}
            self.assertEqual(checks["mixed"]["status"], "unassessed")
            self.assertEqual(checks["cookies"]["status"], "unassessed")

    def test_positive_observation_in_partial_document(self):
        c = Capture(
            "https://example.org",
            200,
            [("Content-Type", "text/html")],
            '<script src="http://example.org/x.js"></script>',
            False,
            0,
        )
        self.assertEqual(
            next(k for k in assess(c)["checks"] if k["id"] == "mixed")["status"],
            "review",
        )

    def test_invalid_targets(self):
        for url in [
            "file:///etc/passwd",
            "http://user:secret@example.org",
            "https://example.org:444",
            "http://a\\b/",
            "https://example.org/#x\nInjected",
            "https://example.org:0",
        ]:
            with self.subTest(url=url), self.assertRaises(InputError):
                parse_target(url)

    def test_rejects_private_and_translation_ranges(self):
        for addr in [
            "127.1.2.3",
            "::1",
            "::ffff:127.0.0.1",
            "64:ff9b::7f00:1",
            "2002:7f00:1::",
            "224.0.0.1",
            "169.254.169.254",
            "100.64.0.1",
        ]:
            with (
                self.subTest(addr=addr),
                patch("socket.getaddrinfo", return_value=[(0, 0, 0, "", (addr, 443))]),
                self.assertRaises(InputError),
            ):
                public_addresses("site.example", 443)

    def test_redirect_revalidated(self):
        with patch(
            "aihpra.collect.fetch_one",
            return_value=(302, [("Location", "http://127.0.0.1/")], b"", True),
        ):
            with self.assertRaises(InputError):
                collect("https://93.184.216.34")

    def test_auditor_challenges_claim_and_citation(self):
        trace = {
            "claim": {
                "control": "hsts",
                "value": "missing",
                "scope": "response",
                "citation": "E1",
            },
            "evidence": [
                {"id": "E1", "control": "hsts", "value": "present", "scope": "response"}
            ],
            "retrieved": ["hsts"],
        }
        self.assertEqual(audit(trace)["cause"], "contradiction")
        trace["claim"]["scope"] = "site"
        self.assertEqual(audit(trace)["cause"], "scope_drift")
        trace["claim"]["scope"] = "response"
        trace["claim"]["citation"] = "E9"
        self.assertEqual(audit(trace)["cause"], "citation_drift")
        trace["retrieved"] = []
        self.assertEqual(audit(trace)["cause"], "retrieval_gap")
        self.assertEqual(
            retrieve("hsts transport strict transport security")[0]["id"], "hsts"
        )
        self.assertEqual(fingerprint(trace), fingerprint(trace))

    def test_api_rejects_wrong_content_type(self):
        response = app.test_client().post("/api/assess", data="url=http://localhost")
        self.assertEqual(response.status_code, 415)
