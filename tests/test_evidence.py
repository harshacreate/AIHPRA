import base64
from account_case import AccountCase
from unittest.mock import patch
from aihpra.collect import collect
from aihpra.assess import assess, demo_capture
from aihpra.evaluate import evaluate


class EvidenceTests(AccountCase):
    def test_claim_exposes_independently_replayable_wording(self):
        c = next(r for r in assess(demo_capture())["checks"] if r["id"] == "csp")
        self.assertIn("header", c["statement"].lower())
        self.assertNotEqual(c["statement"], c["observation"])

    def test_undecodable_content_abstains_on_absence(self):
        with (
            patch("aihpra.collect.resolve", return_value=["93.184.216.34"]),
            patch(
                "aihpra.collect.fetch_one",
                return_value=(
                    200,
                    [("Content-Type", "text/html; charset=utf-8")],
                    b"\xff\xff",
                    True,
                ),
            ),
        ):
            report = assess(collect("https://example.org"))
        self.assertEqual(
            next(c for c in report["checks"] if c["id"] == "mixed")["status"],
            "unassessed",
        )

    def test_editor_one_time_consumption(self):
        api = self.register()
        sealed = base64.b64encode(bytes(range(48))).decode()
        token = api.post("/api/editor", json={"sealed": sealed}).get_json()["ticket"]
        self.assertEqual(
            api.post("/api/editor/consume", json={"ticket": token}).get_json()[
                "sealed"
            ],
            sealed,
        )
        self.assertEqual(
            api.post("/api/editor/consume", json={"ticket": token}).status_code, 410
        )

    def test_benchmark_has_baseline_and_all_six_classes(self):
        result = evaluate()
        self.assertEqual(len(result["classes"]), 6)
        self.assertEqual(result["correct"], result["cases"])
        self.assertLess(result["baselineCorrect"], result["correct"])

    def test_api_rejects_invalid_trace_types(self):
        client = self.register()
        for data in [{}, {"claim": [], "evidence": {}, "retrieved": [{}]}]:
            self.assertEqual(client.post("/api/audit", json=data).status_code, 400)
