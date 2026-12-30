"""Run: python3 -m unittest validation/test_contract_check.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from contract_check import differences, redact


def response(body, request="GET /x"):
    return {"case": {"request": request, "status": 200, "body": body}}


class DifferencesTest(unittest.TestCase):
    def test_equal_responses_have_no_differences(self):
        self.assertEqual(differences(response({"a": [1, {}]}), response({"a": [1, {}]})), {})

    def test_type_changes_are_reported(self):
        for old, new in ((True, 1), (1, 1.0), (None, "null"), ({}, []), ([], None)):
            with self.subTest(old=old, new=new):
                self.assertIn("case", differences(response({"a": old}), response({"a": new})))

    def test_literal_and_nested_keys_do_not_collide(self):
        old = response({"x": {"y": 1}, "x.y": 2})
        new = response({"x": {"y": 1}, "x.y": 3})
        self.assertEqual(differences(old, new), {"case": {'.body["x.y"]': {"before": "2", "after": "3"}}})

    def test_missing_value_differs_from_any_text(self):
        self.assertEqual(differences(response({"a": "absent"}), response({}))["case"][".body.a"], {"before": '"absent"'})

    def test_missing_and_extra_scenarios_are_reported(self):
        self.assertIn("case", differences(response(1), {}))
        self.assertIn("case", differences({}, response(1)))

    def test_financial_report_that_became_an_error(self):
        path = "GET /api/admin/financial-report"
        self.assertIn("case", differences(response([{"students": []}], path), response("Erro DB", path)))


class RedactTest(unittest.TestCase):
    def test_only_the_legacy_token_is_kept(self):
        body = {"token": "fake-jwt-token-1", "user": [{"password": "fake-jwt-token-1", "name": "Ana"}]}
        expected = {"token": "fake-jwt-token-1", "user": [{"password": "<redacted str>", "name": "Ana"}]}
        self.assertEqual(redact(body), expected)
        self.assertEqual(redact(redact(body)), expected)
        self.assertEqual(redact({"token": "fake-jwt-token-1x"}), {"token": "<redacted str>"})


if __name__ == "__main__":
    unittest.main()
