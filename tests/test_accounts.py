import smtplib
from unittest.mock import patch
from account_case import AccountCase
from aihpra.web import app
from aihpra.accounts import db
from aihpra.assess import demo_capture


class VerifiedAccounts(AccountCase):
    def test_anonymous_routes(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        for path in ["/api/sample", "/api/reference"]:
            self.assertEqual(self.client.get(path).status_code, 401)
        for name in ("assess", "audit", "editor", "replay"):
            self.assertEqual(self.client.post("/api/" + name, json={}).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/editor/consume", json={"ticket": "missing"}
            ).status_code,
            410,
        )

    def test_signup_session_logout_login(self):
        t = self.link()
        payload = {
            "token": t,
            "purpose": "create",
            "password": "My studio password 2026!",
        }
        self.assertEqual(self.client.get("/api/sample").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/auth/finish", json={**payload, "password": "short"}
            ).status_code,
            400,
        )
        r = self.client.post("/api/auth/finish", json=payload)
        self.assertEqual(r.status_code, 200)
        self.assertIn("HttpOnly", r.headers["Set-Cookie"])
        self.assertIn("SameSite=Lax", r.headers["Set-Cookie"])
        self.assertEqual(
            self.client.post("/api/auth/finish", json=payload).status_code, 400
        )
        self.assertEqual(self.client.get("/api/sample").status_code, 200)
        self.client.post("/api/auth/logout", json={})
        self.assertEqual(self.client.get("/api/sample").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={"email": "DEVELOPER@gmail.com", "password": payload["password"]},
            ).status_code,
            200,
        )

    def test_reset_revokes_previous_sessions_and_links(self):
        self.register()
        second = app.test_client()
        token = self.link(purpose="reset")
        r = second.post(
            "/api/auth/finish",
            json={
                "purpose": "reset",
                "token": token,
                "password": "a different passphrase for testing",
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/api/sample").status_code, 401)
        self.assertEqual(second.get("/api/sample").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={
                    "email": "developer@gmail.com",
                    "password": "My studio password 2026!",
                },
            ).status_code,
            401,
        )

    def test_mail_failure_then_retry_and_expiry(self):
        self.sent.side_effect = smtplib.SMTPException()
        self.assertEqual(
            self.client.post(
                "/api/auth/start", json={"email": "dev@gmail.com", "purpose": "create"}
            ).status_code,
            503,
        )
        self.sent.side_effect = None
        t = self.link("dev@gmail.com")
        with app.app_context(), db() as conn:
            conn.execute("UPDATE challenges SET expires=0")
        self.assertEqual(
            self.client.post(
                "/api/auth/finish",
                json={
                    "purpose": "create",
                    "token": t,
                    "password": "A reasonable long password",
                },
            ).status_code,
            400,
        )

    def test_origin_guard_and_login_budget(self):
        for _ in range(11):
            r = self.client.post(
                "/api/auth/login",
                json={"email": "wrong@gmail.com", "password": "incorrect"},
            )
        self.assertEqual(r.status_code, 429)
        r = self.client.post(
            "/api/auth/logout", json={}, headers={"Origin": "https://another.example"}
        )
        self.assertEqual(r.status_code, 403)

    def test_domain_comparison_private_and_scoped(self):
        self.register()

        def scan(path):
            capture = demo_capture()
            capture.final_url = "https://atlas.example/release"
            with patch("aihpra.web.collect", return_value=capture):
                return self.client.post(
                    "/api/assess", json={"url": "https://atlas.example/" + path}
                ).get_json()

        a = scan("first")
        self.assertIsNone(a["deployment"]["previous"])
        b = scan("first")
        self.assertEqual(b["deployment"]["previous"]["id"], a["id"])
        self.assertEqual(len(b["deployment"]["unchangedReview"]), 4)
        self.assertIsNone(scan("second")["deployment"]["previous"])
        self.register("second@gmail.com")
        self.assertIsNone(scan("first")["deployment"]["previous"])
        self.assertEqual(
            self.client.post(
                "/api/assess", json={"url": "http://127.0.0.1"}
            ).status_code,
            400,
        )

    def test_existing_account_cannot_be_reregistered(self):
        self.register()
        self.client.post(
            "/api/auth/start",
            json={"purpose": "create", "email": "developer@gmail.com"},
        )
        self.assertIn("existing", self.sent.call_args.args[1])
        self.assertNotIn("#create/", self.sent.call_args.args[2])
        with app.app_context():
            self.assertEqual(
                db().execute("SELECT COUNT(*) FROM users").fetchone()[0], 1
            )
            self.assertNotIn(
                "My studio password",
                db().execute("SELECT password_hash FROM users").fetchone()[0],
            )

    def test_workspace_binding_and_revoked_cookie(self):
        self.register()
        cookie = self.client.get_cookie("aihpra_session").value
        self.assertEqual(
            self.client.get(
                "/api/sample", headers={"X-AIHPRA-Workspace": "another workspace"}
            ).status_code,
            401,
        )
        self.client.post("/api/auth/logout", json={})
        self.client.set_cookie("aihpra_session", cookie)
        self.assertEqual(self.client.get("/api/sample").status_code, 401)

    def test_duplicate_link_submissions_are_atomic(self):
        from concurrent.futures import ThreadPoolExecutor

        token = self.link()

        def submit(_):
            return (
                app.test_client()
                .post(
                    "/api/auth/finish",
                    json={
                        "token": token,
                        "purpose": "create",
                        "password": "parallel activation passphrase",
                    },
                )
                .status_code
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(submit, range(2))), [200, 400])

    def test_deployment_changes_preserve_uncertainty(self):
        self.register()
        initial = demo_capture()
        updated = demo_capture()
        updated.headers = [
            (k, v)
            for k, v in updated.headers
            if k.lower() not in ("strict-transport-security", "set-cookie")
        ]
        updated.headers.append(("content-security-policy", "default-src 'self'"))
        for capture in (initial, updated):
            capture.final_url = "https://atlas.example/"
            with patch("aihpra.web.collect", return_value=capture):
                r = self.client.post(
                    "/api/assess", json={"url": "https://atlas.example/"}
                ).get_json()
        self.assertIn("hsts", r["deployment"]["regressed"])
        self.assertIn("csp", r["deployment"]["improved"])
        self.assertIn("cookies", r["deployment"]["coverageChanged"])

    def test_public_cookie_and_hidden_preview_inbox(self):
        with patch.dict(
            app.config, MAIL_MODE="smtp", PUBLIC_ORIGIN="https://studio.example"
        ):
            token = self.link()
            response = self.client.post(
                "/api/auth/finish",
                json={
                    "purpose": "create",
                    "token": token,
                    "password": "a private test passphrase",
                },
            )
            self.assertIn("Secure", response.headers["Set-Cookie"])
            self.assertIsNone(
                self.client.get("/api/auth/session").get_json()["previewInbox"]
            )

    def test_preview_password_policy_and_public_minimum(self):
        token = self.link()
        short = {"purpose": "create", "token": token, "password": "localQA42"}
        with patch.dict(
            app.config, MAIL_MODE="smtp", PUBLIC_ORIGIN="https://studio.example"
        ):
            self.assertEqual(
                self.client.post("/api/auth/finish", json=short).status_code, 400
            )
            self.assertEqual(
                self.client.get("/api/auth/session").get_json()[
                    "minimumPasswordLength"
                ],
                15,
            )
        self.assertEqual(
            self.client.post("/api/auth/finish", json=short).status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/auth/session").get_json()["minimumPasswordLength"], 8
        )
