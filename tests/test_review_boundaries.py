from dataclasses import replace
from unittest import TestCase
from aihpra.assess import assess, demo_capture
from aihpra.assurance import snapshot, compare
from aihpra.contracts import inspect_json
import json


class ReviewBoundaryTests(TestCase):
    def test_distinct_unlisted_media_cannot_confirm_fix(self):
        base = demo_capture()

        def capture(media, corrected=False):
            headers = [("content-type", media)] + (
                [("x-content-type-options", "nosniff")] if corrected else []
            )
            return snapshot(assess(replace(base, headers=headers), "sample"))

        first = capture("application/pdf")
        same = compare(first, capture("application/pdf; version=1.7", True))
        self.assertEqual(
            next(c["state"] for c in same["changes"] if c["control"] == "nosniff"),
            "improved",
        )
        other = compare(first, capture("image/png", True))
        self.assertFalse(other["compatible"])
        self.assertTrue(all(c["state"] == "incomparable" for c in other["changes"]))
        first["context"].pop("mediaKey", None)
        self.assertFalse(compare(first, first)["compatible"])

    def test_swapped_observation_reference_rejected_by_snapshot(self):
        r = assess(demo_capture(), "sample")
        r["checks"][0]["observationIds"] = r["checks"][1]["observationIds"]
        with self.assertRaises(ValueError):
            snapshot(r)

    def test_overbroad_import_cannot_keep_a_supported_judgment(self):
        r = assess(demo_capture(), "sample")
        finding = r["checks"][0]
        finding["trace"]["claim"]["scope"] = "site"
        next(n for n in r["graph"]["nodes"] if n["id"] == finding["claimId"])[
            "scope"
        ] = "site"
        with self.assertRaises(ValueError):
            snapshot(r)

    def test_release_lists_agree_with_individual_decisions(self):
        r = assess(demo_capture(), "sample")
        r["releaseManifest"]["withheld"].append(r["releaseManifest"]["released"][0])
        with self.assertRaises(ValueError):
            snapshot(r)

    def test_malformed_security_requirement_fails_closed(self):
        spec = {
            "openapi": "3.1.0",
            "paths": {"/x": {"get": {"security": [{"oauth": "scope"}]}}},
        }
        with self.assertRaises(ValueError):
            inspect_json(json.dumps(spec), "openapi")
