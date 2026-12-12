import threading
import unittest
from dataclasses import replace

from aihpra.assess import demo_capture
from aihpra.campaign import plan, execute
from aihpra.collect import InputError


class CampaignTests(unittest.TestCase):
    def test_bounded_manifest_and_private_redirect(self):
        initial = "https://atlas.example/"
        with self.assertRaises(InputError):
            plan(
                {
                    "url": initial,
                    "routes": ["https://elsewhere.example/"],
                    "authorized": True,
                }
            )
        cfg = plan(
            {
                "url": initial,
                "routes": ["/docs", "/logout", "/unused"],
                "authorized": True,
                "limits": {"pages": 2},
            }
        )
        seen = []

        def fixture(url, **kw):
            seen.append(url)
            return replace(
                demo_capture(),
                final_url=url,
                body='<a href="/docs">Docs</a><a href="/logout">Log out</a>',
            )

        result = execute(cfg, threading.Event(), lambda *_: None, fixture, b"test")
        self.assertEqual(seen, [initial, initial + "docs"])
        self.assertEqual(len(result["reports"]), 2)
        self.assertTrue(result["skipped"])

    def test_budget_and_cancel(self):
        with self.assertRaises(InputError):
            plan(
                {
                    "url": "https://atlas.example",
                    "authorized": True,
                    "limits": {"pages": 100},
                }
            )
        cancel = threading.Event()
        cancel.set()
        result = execute(
            plan({"url": "https://atlas.example", "authorized": True}),
            cancel,
            lambda *_: None,
            None,
            b"k",
        )
        self.assertEqual(result["state"], "canceled")
        self.assertEqual(result["reports"], [])

    def test_cross_origin_redirect_never_resolves_next_host(self):
        from unittest.mock import patch
        from aihpra.collect import collect, FetchError

        with (
            patch("aihpra.collect.resolve", return_value=["93.184.216.34"]) as dns,
            patch(
                "aihpra.collect.fetch_one",
                return_value=(302, [("location", "https://other.example/")], b"", True),
            ),
        ):
            with self.assertRaises(FetchError):
                collect("https://atlas.example", allowed_origin="https://atlas.example")
            self.assertEqual(dns.call_count, 1)
