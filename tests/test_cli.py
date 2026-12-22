import tempfile
import unittest
from pathlib import Path

from cli import parse_cli_args


class TestCLI(unittest.TestCase):
    def test_parse_output_and_optimized_options(self):
        with tempfile.TemporaryDirectory() as temp:
            options = parse_cli_args([temp, "--output", "context.txt", "--optimized"])
            self.assertEqual(options["preset_folder"], Path(temp).resolve())
            self.assertEqual(options["output_path"], Path("context.txt"))
            self.assertTrue(options["force_optimized"])
            self.assertFalse(options["copy_to_clipboard"])

    def test_parse_clipboard_alias_and_help(self):
        options = parse_cli_args(["--copy", "--help"])
        self.assertTrue(options["copy_to_clipboard"])
        self.assertTrue(options["show_help"])


if __name__ == "__main__":
    unittest.main()
