from unittest.mock import patch
from account_case import AccountCase


class WorkspaceTests(AccountCase):
    def test_previous_capture_summary_withholds_fix_on_partial_body(self):
        from dataclasses import replace
        from aihpra.assess import demo_capture

        self.register()
        cap = replace(demo_capture(), final_url="https://atlas.example/account")
        changed = replace(
            cap,
            complete=False,
            headers=cap.headers + [("content-security-policy", "default-src 'self'")],
        )
        for capture in [cap, changed]:
            with patch("aihpra.web.collect", return_value=capture):
                result = self.client.post(
                    "/api/assess", json={"url": cap.final_url}
                ).json
        self.assertNotIn("csp", result["deployment"]["improved"])

    def test_explicit_conjunction_has_separate_judgments(self):
        self.register()
        trace = self.client.get("/api/fixture/before").json["checks"]
        evidence = [c["trace"]["evidence"][0] for c in trace]
        r = self.client.post(
            "/api/atoms",
            json={
                "text": "csp is missing on this response AND tls is present on the site",
                "evidence": evidence,
                "retrieved": ["csp", "tls"],
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            [c["result"]["judgment"] for c in r.json["atoms"]],
            ["supported", "out-of-scope"],
        )
        self.assertEqual(
            self.client.post(
                "/api/atoms",
                json={"text": "it's safe", "evidence": [], "retrieved": []},
            ).status_code,
            400,
        )

    def test_unavailable_model_abstains_with_recoverable_status(self):
        self.register()
        with patch("aihpra.replay.replay", side_effect=RuntimeError("adapter failed")):
            r = self.client.post(
                "/api/replay", json={"claim": "A", "passages": ["B"], "citation": 0}
            )
            self.assertEqual(r.status_code, 503)
            self.assertIn("unavailable", r.json["error"])

    def test_promotion_is_explicit_scoped_and_concurrent_safe(self):
        self.register()
        a = self.client.get("/api/fixture/before").json
        b = self.client.get("/api/fixture/after").json
        post = lambda action, r, old=None: self.client.post(
            "/api/comparison/" + action,
            json={"project": r["origin"], "report": r["id"], "previous": old},
        )
        self.assertIsNone(post("compare", b).json["comparison"])
        self.assertEqual(post("promote", a).status_code, 200)
        result = post("compare", b).json["comparison"]
        self.assertEqual(
            next(x["state"] for x in result["changes"] if x["control"] == "csp"),
            "improved",
        )
        self.assertEqual(post("promote", b).status_code, 409)
        self.assertEqual(
            self.client.get("/api/projects").json["projects"][0]["baseline"]["id"],
            a["id"],
        )
        lost = self.client.get("/api/fixture/lost").json
        self.assertFalse(post("compare", lost).json["comparison"]["compatible"])
        self.assertEqual(post("promote", lost, a["id"]).status_code, 400)
        self.register("other@gmail.com")
        self.assertEqual(self.client.get("/api/projects").json["projects"], [])
        self.assertEqual(post("compare", b).status_code, 404)

    def test_lab_expectations_and_access(self):
        self.assertEqual(self.client.get("/api/interventions").status_code, 401)
        self.register()
        for row in self.client.get("/api/interventions").json["cases"]:
            case = self.client.post("/api/interventions", json={"case": row["id"]}).json
            self.assertEqual(case["expected"], case["afterResult"]["judgment"], row)
            self.assertEqual(case["toolCalls"], 0)
            self.assertEqual(case["beforeResult"], case["repairResult"])
