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
            self.assertIn("??? src/", tree)
            self.assertIn("??? image.png", tree)
            self.assertNotIn("node_modules", tree)
            self.assertNotIn("hidden.js", tree)
            self.assertNotIn("debug.log", tree)
            self.assertNotIn(".env", tree)

    def test_tree_handles_deep_directories_without_recursion_error(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            root.mkdir()
            current = root
            for index in range(120):
                current = current / "d"
                current.mkdir()
            (current / "leaf.py").write_text("pass", encoding="utf-8")
            tree = render_project_tree(root, {"ignored_folders": set()})
            self.assertIn("leaf.py", tree)

    def test_tree_displays_symlinks_without_following_them(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            target = Path(temp) / "target"
            root.mkdir()
            target.mkdir()
            (target / "hidden.py").write_text("pass", encoding="utf-8")
            link = root / "linked"
            try:
                link.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Criação de links simbólicos não permitida neste ambiente")
            tree = render_project_tree(root, {"ignored_folders": set()})
            self.assertIn("linked@", tree)
            self.assertNotIn("hidden.py", tree)


if __name__ == "__main__":
    unittest.main()
