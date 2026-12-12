import unittest
from copy import deepcopy
from aihpra.halluscope import audit
from aihpra.assess import policy
from aihpra.collect import Capture


class DependencyTests(unittest.TestCase):
    def test_snapshot_rejects_changed_redacted_observation(self):
        from aihpra.assess import demo_capture, assess
        from aihpra.assurance import snapshot

        r = assess(demo_capture(), "sample")
        self.assertEqual(len(r["evidenceManifest"]["observations"]), 9)
        r["checks"][0]["trace"]["evidence"][0]["summary"] = "A different observed fact."
        with self.assertRaises(ValueError):
            snapshot(r)

    def test_incomplete_identity_never_implies_a_different_capture(self):
        t = self.trace()
        t["schema"] = "trace/2"
        t["evidence"][0].pop("capture")
        self.assertEqual(audit(t)["failures"], ["missing_context"])

    def test_duplicate_identity_cannot_establish_independent_conflict(self):
        t = self.trace()
        t["evidence"].append(dict(t["evidence"][0], value="missing"))
        self.assertEqual(audit(t)["judgment"], "insufficient-evidence")
        self.assertEqual(audit(t)["conflictingIds"], [])

    def trace(self):
        claim = dict(
            control="framing",
            scope="response",
            value="present",
            citation="e",
            route="r",
            capture="a",
        )
        return {
            "claim": claim,
            "retrieved": ["framing"],
            "evidence": [
                {"id": "e", **{k: v for k, v in claim.items() if k != "citation"}}
            ],
        }

    def test_missing_citation_blocks_comparison(self):
        t = self.trace()
        t["evidence"] = []
        r = audit(t)
        self.assertEqual(r["failures"], ["citation_drift"])
        self.assertIn("value", r["unevaluable"])

    def test_stale_opposite_is_not_a_contradiction(self):
        t = self.trace()
        t["evidence"][0].update(capture="b", value="missing")
        r = audit(t)
        self.assertEqual(r["failures"], ["stale_context"])
        self.assertEqual(r["release"], "withhold")

    def test_enforcing_policy_wins_and_first_duplicate_counts(self):
        cap = Capture(
            "https://sample.example",
            200,
            [
                ("Content-Type", "text/html"),
                ("X-Frame-Options", "DENY"),
                (
                    "Content-Security-Policy",
                    "frame-ancestors *; frame-ancestors 'none'",
                ),
            ],
            "",
            True,
            0,
        )
        self.assertEqual(policy(cap)[1][1], "missing")


class ConfigTests(unittest.TestCase):
    def test_review_redacts_and_locates(self):
        from aihpra.config_review import review, BEFORE, AFTER

        self.assertEqual(review(BEFORE, "/guide")["state"], "review")
        found = review(AFTER + "PrivateToken = 'synthetic-secret'\n", "/guide")
        self.assertEqual(found["state"], "declared")
        self.assertEqual(found["locator"]["line"], 5)
        self.assertNotIn("synthetic-secret", str(found))

    def test_overlapping_blocks_or_dynamic_targets_abstain(self):
        from aihpra.config_review import review, AFTER

        self.assertEqual(
            review(AFTER + '\n[[headers]]\nfor="/guide"\n[headers.values]\n', "/guide")[
                "state"
            ],
            "unassessed",
        )
        self.assertEqual(
            review(AFTER + '\n[[redirects]]\nfrom="/*"\nto="/app"\n', "/guide")[
                "state"
            ],
            "unassessed",
        )
        with self.assertRaises(ValueError):
            review("broken [", "/guide")

    def test_fixture_requires_review_digest(self):
        from aihpra.config_trial import run_trial, preview

        with self.assertRaises(ValueError):
            run_trial("x")
        out = run_trial(preview()["digest"])
        self.assertEqual(out["requests"], [3, 3])
        self.assertEqual(
            sorted(c["change"] for c in out["routes"]),
            ["improved", "improved", "incomparable"],
        )
        self.assertTrue(
            all(c["beforeEvidence"] and c["afterEvidence"] for c in out["routes"])
        )

    def test_static_control_declarations_and_ambiguous_locator(self):
        from aihpra.config_review import AFTER, review

        found = review(AFTER + 'Content-Security-Policy = "frame-ancestors *"\n', "/")
        rows = {x["control"]: x for x in found["declarations"]}
        self.assertEqual(rows["framing"]["state"], "review")
        self.assertEqual(rows["referrer"]["state"], "declared")
        self.assertEqual(rows["csp"]["locator"]["line"], 6)
        tricky = (
            AFTER.replace("[[headers]]", '[[ "headers" ]]').replace('"/*"', '"/other"')
            + AFTER
        )
        self.assertIsNone(review(tricky, "/")["locator"])

    def test_unavailable_evidence_never_released_by_combined(self):
        from aihpra.selection import combine

        self.assertEqual(
            combine({"judgment": "supported"}, None), "insufficient-evidence"
        )
        self.assertEqual(
            combine(
                {"judgment": "out-of-scope"},
                {"verdict": "supported", "cause": "grounded"},
            ),
            "out-of-scope",
        )
