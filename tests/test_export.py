import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from export import copy_text, save_text


class TestExport(unittest.TestCase):
    def test_save_text_creates_parent_directory_and_uses_utf8(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "nested" / "context.txt"
            save_text("a??o", destination)
            self.assertEqual(destination.read_text(encoding="utf-8"), "a??o")

    @patch("export.pyperclip.copy")
    def test_copy_text_delegates_to_clipboard(self, clipboard_copy):
        copy_text("contexto")
        clipboard_copy.assert_called_once_with("contexto")


if __name__ == "__main__":
    unittest.main()
