import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from jsondiff.cli import main, parse_ignore_keys


def write_document(directory, name, payload):
    path = Path(directory) / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def run_cli(arguments):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(arguments)
    return code, buffer.getvalue()


class IdenticalDocumentsTest(unittest.TestCase):
    def test_exit_zero_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = write_document(tmp, "a.json", {"a": 1, "b": [1, 2]})
            right = write_document(tmp, "b.json", {"b": [1, 2], "a": 1})
            code, output = run_cli([left, right])
        self.assertEqual(code, 0)
        self.assertIn("no structural differences", output)


class DifferingDocumentsTest(unittest.TestCase):
    def test_exit_one_and_text_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = write_document(tmp, "a.json", {"a": 1, "gone": True})
            right = write_document(tmp, "b.json", {"a": 2, "new": "x"})
            code, output = run_cli([left, right])
        self.assertEqual(code, 1)
        self.assertIn("~ $.a: 1 -> 2", output)
        self.assertIn("- $.gone = true", output)
        self.assertIn('+ $.new = "x"', output)

    def test_ignore_keys_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = write_document(tmp, "a.json", {"ts": 1, "value": 1})
            right = write_document(tmp, "b.json", {"ts": 2, "value": 1})
            code, output = run_cli([left, right, "--ignore-keys", "ts"])
        self.assertEqual(code, 0)
        self.assertIn("no structural differences", output)

    def test_json_format_reports_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = write_document(tmp, "a.json", {"a": 1})
            right = write_document(tmp, "b.json", {"a": 2})
            code, output = run_cli([left, right, "--format", "json"])
        payload = json.loads(output)
        self.assertEqual(code, 1)
        self.assertEqual(payload["summary"]["changed"], 1)
        self.assertEqual(payload["changes"][0]["path"], "$.a")


class ErrorHandlingTest(unittest.TestCase):
    def test_missing_file_exits_two(self):
        code, _ = run_cli(["/nonexistent/a.json", "/nonexistent/b.json"])
        self.assertEqual(code, 2)

    def test_negative_max_changes_is_rejected(self):
        with self.assertRaises(SystemExit):
            main(["a.json", "b.json", "--max-changes", "-1"])


class IgnoreKeyParsingTest(unittest.TestCase):
    def test_blanks_and_duplicates_are_dropped(self):
        self.assertEqual(parse_ignore_keys(" ts, , ts ,rev"), ("rev", "ts"))

    def test_empty_string_yields_empty_tuple(self):
        self.assertEqual(parse_ignore_keys(""), ())


if __name__ == "__main__":
    unittest.main()
