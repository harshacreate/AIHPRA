from account_case import AccountCase


class ReplayTests(AccountCase):
    def test_replays_natural_language_evidence(self):
        r = self.register().post(
            "/api/replay",
            json={
                "claim": "The library is closed.",
                "passages": [
                    "The library is open today.",
                    "The train departs at noon.",
                ],
                "citation": 0,
            },
        )
        self.assertEqual(r.status_code, 200)
        result = r.get_json()
        self.assertEqual(result["pairs"][0]["label"], "contradiction")
        self.assertTrue(result["fingerprint"].startswith("NLI-"))

    def test_empty_passages_rejected(self):
        self.assertEqual(
            self.register()
            .post("/api/replay", json={"claim": "A", "passages": [], "citation": 0})
            .status_code,
            400,
        )
