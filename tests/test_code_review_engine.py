"""Tests for safe, offline code review."""
import unittest

from core.code_review_engine import review_code, format_code_review


class CodeReviewTests(unittest.TestCase):
    def test_valid_python(self):
        report = review_code("def add(a, b):\n    return a + b\n")
        self.assertTrue(report["syntax_valid"])
        self.assertEqual(report["finding_count"], 0)

    def test_syntax_error_has_line(self):
        report = review_code("def broken(:\n    pass\n")
        self.assertFalse(report["syntax_valid"])
        self.assertEqual(report["findings"][0]["severity"], "BLOCKER")
        self.assertEqual(report["findings"][0]["line"], 1)

    def test_mutable_default_and_bare_except(self):
        report = review_code("def collect(items=[]):\n    try:\n        return items\n    except:\n        return []\n")
        messages = [item["message"] for item in report["findings"]]
        self.assertTrue(any("mutable default" in message for message in messages))
        self.assertTrue(any("Bare except" in message for message in messages))

    def test_secret_and_dynamic_execution_warnings(self):
        report = review_code('API_KEY = "sk-abcdefghijklmnopqrstuvwxyz"\nvalue = eval(user_input)\n')
        self.assertTrue(any(item["severity"] == "HIGH" for item in report["findings"]))
        self.assertTrue(any("eval()" in item["message"] for item in report["findings"]))

    def test_non_python_is_not_compiled_or_run(self):
        report = review_code("const x = 1;", "javascript")
        self.assertIsNone(report["syntax_valid"])
        self.assertIn("text only", report["execution"])

    def test_report_is_readable(self):
        rendered = format_code_review(review_code("x = 1\n"))
        self.assertIn("ULTRON CODE REVIEW", rendered)
        self.assertIn("Quality indicator:", rendered)
        self.assertIn("no code was executed", rendered.lower())

    def test_non_text_input_is_rejected(self):
        with self.assertRaises(TypeError):
            review_code(None)


if __name__ == "__main__":
    unittest.main()
