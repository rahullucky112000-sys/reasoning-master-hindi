import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("question_importer", ROOT / "tools" / "import_questions.py")
IMPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORTER)


class ConnectionConfigTests(unittest.TestCase):
    def test_trims_outer_whitespace(self):
        url, key = IMPORTER.validate_connection_config(
            "  https://example.supabase.co  ", "  ascii-test-key  "
        )
        self.assertEqual(url, "https://example.supabase.co")
        self.assertEqual(key, "ascii-test-key")

    def test_rejects_non_ascii_key_without_echoing_it(self):
        with self.assertRaisesRegex(ValueError, "non-ASCII"):
            IMPORTER.validate_connection_config("https://example.supabase.co", "हिन्दी-secret")

    def test_rejects_line_break_in_key(self):
        with self.assertRaisesRegex(ValueError, "line break"):
            IMPORTER.validate_connection_config("https://example.supabase.co", "abc\\ndef")

    def test_rejects_non_https_url(self):
        with self.assertRaisesRegex(ValueError, "https://"):
            IMPORTER.validate_connection_config("http://example.supabase.co", "ascii-key")


if __name__ == "__main__":
    unittest.main()
