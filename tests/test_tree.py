import tempfile
import unittest
from pathlib import Path

from tree import render_project_tree


class TestProjectTree(unittest.TestCase):
    def test_tree_includes_all_file_types_and_ignores_configured_items(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "sample"
            root.mkdir()
            (root / "src").mkdir()
            (root / "src" / "main.py").write_text("pass", encoding="utf-8")
            (root / "image.png").write_bytes(b"image")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "hidden.js").write_text("", encoding="utf-8")
            (root / "debug.log").write_text("", encoding="utf-8")
            (root / ".env").write_text("SECRET=x", encoding="utf-8")
            config = {
                "ignored_folders": {"node_modules"},
                "ignored_files": set(),
                "ignored_suffixes": (".log",),
            }
            tree = render_project_tree(root, config)
            self.assertIn("main.py", tree)
            self.assertIn("image.png", tree)
            self.assertNotIn("node_modules", tree)
            self.assertNotIn("hidden.js", tree)
            self.assertNotIn("debug.log", tree)
            self.assertNotIn(".env", tree)


if __name__ == "__main__":
    unittest.main()
