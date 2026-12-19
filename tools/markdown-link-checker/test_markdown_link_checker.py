import tempfile
import unittest
from pathlib import Path

from markdown_link_checker import check_file, markdown_targets


class MarkdownLinkCheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "README.md"

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_source(self, content: str) -> None:
        self.source.write_text(content, encoding="utf-8")

    def test_existing_relative_and_external_links_pass(self):
        (self.root / "guide.md").write_text("# Guide\n", encoding="utf-8")
        self.write_source(
            "[guide](guide.md)\n"
            "[external](https://example.com/docs)\n"
            "[email](mailto:hello@example.com)\n"
        )

        self.assertEqual(check_file(self.source, self.root), [])

    def test_missing_local_link_is_reported_with_line_number(self):
        self.write_source("First line\n[missing](docs/not-here.md)\n")

        issues = check_file(self.source, self.root)

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].line, 2)
        self.assertEqual(issues[0].target, "docs/not-here.md")

    def test_code_fences_and_inline_code_are_ignored(self):
        tick = chr(96)
        self.write_source(
            "Example: " + tick + "[not a link](missing.md)" + tick + "\n"
            "~~~markdown\n"
            "[also not a link](missing.md)\n"
            "~~~\n"
            "[real link](missing.md)\n"
        )

        issues = check_file(self.source, self.root)

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].line, 6)

    def test_percent_encoded_spaces_are_resolved(self):
        (self.root / "design notes.md").write_text("Notes\n", encoding="utf-8")
        self.write_source("[notes](design%20notes.md#overview)\n")

        self.assertEqual(check_file(self.source, self.root), [])

    def test_markdown_target_extraction_handles_images(self):
        targets = list(markdown_targets(["![diagram](images/flow.svg)\n"]))

        self.assertEqual(targets, [(1, "images/flow.svg")])


if __name__ == "__main__":
    unittest.main()
