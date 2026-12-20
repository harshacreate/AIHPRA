import unittest

from scripts.build_sbom import parse_pins, spdx_document
from scripts.check_secret_patterns import findings


class SupplyChainTests(unittest.TestCase):
    def test_only_exact_pins_are_accepted(self):
        self.assertEqual(parse_pins("# note\nFlask==3.1.3\n  # via app\n"), [("flask", "3.1.3")])
        with self.assertRaises(ValueError):
            parse_pins("flask>=3\n")

    def test_document_identifies_scope_and_packages(self):
        result = spdx_document([("flask", "3.1.3")], "a" * 64, "2026-12-20T05:22:03Z")
        self.assertEqual(result["spdxVersion"], "SPDX-2.3")
        self.assertEqual(result["packages"][0]["versionInfo"], "3.1.3")
        self.assertEqual(result["packages"][0]["licenseDeclared"], "NOASSERTION")

    def test_guard_reports_lines_without_values(self):
        sample = "safe\n" + "ghp_" + "A" * 36
        self.assertEqual(findings(sample), [2])
        self.assertEqual(findings("ordinary example text"), [])
