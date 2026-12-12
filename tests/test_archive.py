import unittest
from scripts.generate_archive import parse_reply
from scripts.replay_archive import compare_headers, evaluate_generations, summarize


class ArchivedFixtureTests(unittest.TestCase):
    def test_confirmation_policies_require_two_supported_sources_and_known_route(self):
        from scripts.replay_archive import confirmation_policies
        supported = {"verdict": "supported"}
        example = {"verdict": "YES", "retrievalNli": supported, "captureNli": supported,
                   "retrieved": "Route /help. Header present.", "capture": "Route /checkout. Header present."}
        self.assertEqual(confirmation_policies(example), {"retrieval": True, "both": True, "routeAndBoth": False})
        self.assertTrue(confirmation_policies({**example, "retrieved": example["capture"]})["routeAndBoth"])
        self.assertFalse(any(confirmation_policies({**example, "verdict": "UNKNOWN"}).values()))
        self.assertFalse(confirmation_policies({**example, "retrieved": "Header present.", "capture": "Header present."})["routeAndBoth"])

    def test_reference_positive_is_a_policy_failure(self):
        result=compare_headers()
        self.assertEqual(len(result),31)
        missing=next(row for row in result if row["id"]=="M01")
        self.assertTrue(missing["expectedReview"])
        self.assertTrue(missing["actualReview"])

    def test_confusion_counts_and_unknown_answers(self):
        rows=[{"condition":"aligned","expected":"YES","verdict":"YES"},
              {"condition":"aligned","expected":"NO","verdict":"UNKNOWN"},
              {"condition":"aligned","expected":"NO","verdict":"YES"}]
        summary=summarize(rows)["aligned"]
        self.assertEqual([summary[k] for k in ("correct","wrong","abstain","n")],[1,1,1,3])

    def test_missing_reason_abstains_without_neural_verdict(self):
        row={"reason":"","capture":"test","retrieved":"different","condition":"off_topic","expected":"YES","verdict":"UNPARSED"}
        item=evaluate_generations([row])[0]
        self.assertIsNone(item["captureNli"])
        self.assertIsNone(item["retrievalNli"])



class GenerationFormatTests(unittest.TestCase):
    def test_preserves_same_line_reason_and_plain_suffix(self):
        for text in ("Verdict: YES, Reason: Both cookies are flagged.", "YES. Both cookies are flagged."):
            self.assertEqual(parse_reply(text),("YES","Both cookies are flagged."))
