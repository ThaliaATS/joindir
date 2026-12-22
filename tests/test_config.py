import tempfile
import unittest
from pathlib import Path

from config import (
	DEFAULT_CONFIG,
	load_list,
	normalize_extension,
	normalize_plain,
	save_list,
)


class TestConfig(unittest.TestCase):
	def setUp(self):
		self.temp_dir = tempfile.TemporaryDirectory()
		self.base_path = Path(self.temp_dir.name)

	def tearDown(self):
		self.temp_dir.cleanup()

	def test_normalize_extension(self):
		self.assertEqual(normalize_extension("py"), ".py")
		self.assertEqual(normalize_extension(".PY"), ".py")
		self.assertEqual(normalize_extension(" .js "), ".js")
		self.assertEqual(normalize_extension(""), "")

	def test_normalize_plain(self):
		self.assertEqual(normalize_plain(" node_modules "), "node_modules")

	def test_save_and_load_list(self):
		test_file = self.base_path / "test_list.txt"
		values = ["beta", "alpha", "Gamma", "alpha", "ALPHA"]
		save_list(test_file, values)

		loaded = load_list(test_file)
		# Devem estar ordenados e sem duplicatas
		self.assertEqual(loaded, ["alpha", "beta", "Gamma"])

	def test_load_list_rejects_invalid_utf8_instead_of_silently_dropping_bytes(self):
		test_file = self.base_path / "invalid.txt"
		test_file.write_bytes(b"valid\ninvalid-\xff")
		with self.assertRaisesRegex(ValueError, "deve estar em UTF-8"):
			load_list(test_file)


if __name__ == "__main__":
	unittest.main()

