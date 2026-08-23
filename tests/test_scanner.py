import tempfile
import unittest
from pathlib import Path

from config import DEFAULT_CONFIG
from scanner import matches_gitignore, read_file, scan_folder


class TestScanner(unittest.TestCase):
	def setUp(self):
		self.temp_dir = tempfile.TemporaryDirectory()
		self.base_path = Path(self.temp_dir.name)

		self.config = {
			"extensions": {".py", ".md", ".json"},
			"ignored_folders": {"node_modules", ".git", "build"},
			"ignored_suffixes": (".log", "-lock.json"),
			"ignored_files": {"package-lock.json", ".ds_store"},
		}

	def tearDown(self):
		self.temp_dir.cleanup()

	def test_scan_folder_valid_files(self):
		(self.base_path / "main.py").write_text("print('hello')", encoding="utf-8")
		(self.base_path / "README.md").write_text("# Readme", encoding="utf-8")
		(self.base_path / "test.txt").write_text("text file", encoding="utf-8")  # not in extensions

		known = set()
		file_bases = {}
		found = scan_folder(self.base_path, known, self.config, file_bases=file_bases)

		found_names = [f.name for f in found]
		self.assertIn("main.py", found_names)
		self.assertIn("README.md", found_names)
		self.assertNotIn("test.txt", found_names)

	def test_scan_folder_prunes_ignored_folders(self):
		node_modules = self.base_path / "node_modules" / "some_pkg"
		node_modules.mkdir(parents=True)
		(node_modules / "index.js").write_text("console.log()", encoding="utf-8")
		(node_modules / "module.py").write_text("# module", encoding="utf-8")

		src = self.base_path / "src"
		src.mkdir()
		(src / "app.py").write_text("print('app')", encoding="utf-8")

		known = set()
		found = scan_folder(self.base_path, known, self.config)

		found_names = [f.name for f in found]
		self.assertIn("app.py", found_names)
		self.assertNotIn("module.py", found_names)

	def test_scan_folder_ignores_suffixes_and_files(self):
		(self.base_path / "app.log").write_text("logs", encoding="utf-8")
		(self.base_path / "package-lock.json").write_text("{}", encoding="utf-8")
		(self.base_path / "valid.json").write_text("{}", encoding="utf-8")

		known = set()
		found = scan_folder(self.base_path, known, self.config)

		found_names = [f.name for f in found]
		self.assertNotIn("app.log", found_names)
		self.assertNotIn("package-lock.json", found_names)
		self.assertIn("valid.json", found_names)

	def test_matches_gitignore(self):
		patterns = ["dist", "*.log", "temp/"]
		self.assertTrue(matches_gitignore(["dist", "bundle.js"], patterns))
		self.assertTrue(matches_gitignore(["logs", "error.log"], patterns))
		self.assertFalse(matches_gitignore(["src", "index.py"], patterns))

	def test_read_file_binary_rejection(self):
		bin_file = self.base_path / "binary.dat"
		bin_file.write_bytes(b"\x00\x01\x02\x03\x04\xff")

		text_file = self.base_path / "text.py"
		text_file.write_text("print('valid')", encoding="utf-8")

		self.assertIsNone(read_file(bin_file))
		self.assertEqual(read_file(text_file), "print('valid')")


if __name__ == "__main__":
	unittest.main()

