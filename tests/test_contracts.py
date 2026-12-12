import unittest
from aihpra.contracts import inspect_json


class InputTests(unittest.TestCase):
    def test_offline_contract_uses_operation_overrides(self):
        data = '{"openapi":"3.1.0","security":[{"oauth":[]}],"paths":{"/a":{"get":{},"post":{"security":[]}},"/b":{"$ref":"https://unused.example/spec"}}}'
        r = inspect_json(data, "openapi")["counts"]
        self.assertEqual(
            r,
            {
                "operations": 2,
                "declaredSecurity": 1,
                "noMandatorySecurityDeclared": 1,
                "unresolvedPathReferences": 1,
            },
        )

    def test_selected_manifest_counts_only(self):
        r = inspect_json(
            '{"dependencies":{"foo":"1.0.0","bar":"^2"},"scripts":{"postinstall":"ignored"}}',
            "dependencies",
        )
        self.assertEqual(r["counts"], {"declarations": 2, "exactVersions": 1})
        self.assertNotIn("postinstall", str(r))
        for data in ['{"a":1,"a":2}', "x" * 65537, "[]"]:
            with self.assertRaises(ValueError):
                inspect_json(data, "dependencies")
