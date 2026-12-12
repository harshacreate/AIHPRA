from unittest.mock import patch
from account_case import AccountCase
from aihpra.halluscope import audit, validate_trace
from aihpra.laboratory import reference


class CapstoneApiTests(AccountCase):
    def test_fixture_auth_scope_and_unavailable_adapter(self):
        self.assertEqual(self.client.get("/api/config-trial").status_code, 401)
        self.register()
        preview = self.client.get("/api/config-trial").json
        body = {"reviewed": True, "digest": preview["digest"]}
        self.assertEqual(
            self.client.post(
                "/api/config-trial", json=body | {"url": "http://localhost"}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/config-trial", json=body | {"digest": "stale"}
            ).status_code,
            400,
        )
        with patch("aihpra.lab_socket.request_trial", side_effect=OSError):
            self.assertEqual(
                self.client.post("/api/config-trial", json=body).status_code, 503
            )

    def test_prior_comparison_retention_and_owner(self):
        self.register()
        previous = None
        ids = []
        for stage in ("before", "after", "before", "after", "before"):
            r = self.client.get("/api/fixture/" + stage).json
            body = {"project": r["origin"], "report": r["id"]}
            self.assertEqual(
                self.client.post(
                    "/api/comparison/promote", json=body | {"previous": previous}
                ).status_code,
                200,
            )
            previous = r["id"]
            ids.append(previous)
        history = self.client.get("/api/projects").json["projects"][0]["history"]
        self.assertEqual([h["id"] for h in history], list(reversed(ids[1:-1])))
        self.assertEqual(
            self.client.post(
                "/api/comparison/compare", json=body | {"revision": ids[0]}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                "/api/comparison/compare", json=body | {"revision": ids[1]}
            ).json["comparison"]["prior"],
            ids[1],
        )
        self.register("other@gmail.com")
        self.assertEqual(
            self.client.post(
                "/api/comparison/compare", json=body | {"revision": ids[1]}
            ).status_code,
            404,
        )

    def test_imported_context_and_applicability(self):
        t = reference()
        t["schema"] = "trace/2"
        for row in (t["claim"], t["evidence"][0]):
            row.pop("capture")
        self.assertEqual(audit(t)["judgment"], "insufficient-evidence")
        t = reference()
        t["evidence"][0]["coverage"] = "inapplicable"
        self.assertIn("inapplicable", audit(t)["failures"])
        t["evidence"][0]["coverage"] = ["invalid"]
        self.assertFalse(validate_trace(t))
