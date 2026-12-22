import unittest
from pathlib import Path

from content import (
	_collapse_internal_spaces,
	_strip_comment_only_lines,
	optimize_content,
	render_text,
	strip_version_comment,
)


class TestContent(unittest.TestCase):
	def test_strip_version_comment(self):
		py_code = "# versao: 260802\n\ndef main():\n    pass"
		self.assertEqual(strip_version_comment(py_code), "def main():\n    pass")

		js_code = "// Version 1.0\nconsole.log('hi');"
		self.assertEqual(strip_version_comment(js_code), "console.log('hi');")

		no_version = "def main():\n    # not a version comment\n    pass"
		self.assertEqual(strip_version_comment(no_version), no_version)

	def test_optimize_content_code(self):
		code = """# Comment line
def calculate():
    x = 10    +    20
    # Another comment
    return x

"""
		optimized = optimize_content(code, is_markdown=False)
		expected = "def calculate():\n    x = 10 + 20\n    return x"
		self.assertEqual(optimized, expected)

	def test_optimize_content_preserves_markdown_headers(self):
		md_content = """# Main Header

This is a paragraph.

## Sub Header

- Item 1
- Item 2
<!-- HTML comment -->
"""
		optimized = optimize_content(md_content, is_markdown=True)
		self.assertIn("# Main Header", optimized)
		self.assertIn("## Sub Header", optimized)
		self.assertNotIn("<!-- HTML comment -->", optimized)

	def test_render_text_structure(self):
		entries = [
			("my-project/src/main.py", "print('hello')", False),
			("my-project/src/utils.py", "def helper(): pass", False),
		]

		rendered = render_text(entries, project_name="my-project")

		self.assertTrue(rendered.startswith("FILES:"))
		self.assertNotIn("PROJECT:", rendered)
		self.assertIn("FILES:\n- my-project/src/main.py\n- my-project/src/utils.py", rendered)
		self.assertIn("=" * 40, rendered)
		self.assertIn("FILE: my-project/src/main.py\n\nprint('hello')", rendered)
		self.assertIn("FILE: my-project/src/utils.py\n\ndef helper(): pass", rendered)


if __name__ == "__main__":
	unittest.main()

