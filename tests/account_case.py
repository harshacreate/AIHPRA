import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from aihpra.web import app
from aihpra.accounts import init_schema


class AccountCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        settings = patch.dict(
            app.config,
            AUTH_DB=str(Path(temp.name) / "test.db"),
            PUBLIC_ORIGIN="http://127.0.0.1:8713",
            MAIL_MODE="preview",
        )
        settings.start()
        self.addCleanup(settings.stop)
        with app.app_context():
            init_schema()
        self.mail = patch("aihpra.accounts.deliver")
        self.sent = self.mail.start()
        self.addCleanup(self.mail.stop)
        self.client = app.test_client()

    def link(self, email="developer@gmail.com", purpose="create"):
        response = self.client.post(
            "/api/auth/start", json={"email": email, "purpose": purpose}
        )
        self.assertEqual(response.status_code, 202, response.get_json())
        body = self.sent.call_args.args[2]
        return re.search(r"#(?:create|reset)/([A-Za-z0-9_-]+)", body)[1]

    def register(self, email="developer@gmail.com"):
        token = self.link(email)
        response = self.client.post(
            "/api/auth/finish",
            json={
                "token": token,
                "password": "My studio password 2026!",
                "purpose": "create",
            },
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        return self.client
