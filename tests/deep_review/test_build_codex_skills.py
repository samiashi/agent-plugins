"""The Codex build renders every Markdown file of a skill, not only SKILL.md."""

import contextlib
import importlib.util
import io
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "plugins/deep-review/scripts/build_codex_skills.py"


def load_module():
    spec = importlib.util.spec_from_file_location("build_codex_skills", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(module)
    return module


class ReferenceFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        self.build = load_module()
        self.source, self.target = root / "skills", root / "codex-skills"
        self.write("demo/SKILL.md", "---\nname: demo\n---\nRead [more](more.md).\n")
        (self.source / "design/agents").mkdir(parents=True)
        (self.source / "design/agents/openai.yaml").write_text("x: 1\n")
        for name, value in {
            "ROOT": root,
            "SOURCE": self.source,
            "TARGET": self.target,
            "SKILLS": ("demo",),
            "SPECIFIC": {},
        }.items():
            patch = mock.patch.object(self.build, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, name, text):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_build(self, *args):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["build", *args]), contextlib.redirect_stdout(out):
            return self.build.main(), out.getvalue()

    def test_renders_reference_files_and_reports_them_stale(self):
        self.write("demo/more.md", "First.\n")
        self.assertEqual(self.run_build()[0], 0)
        self.assertEqual((self.target / "demo/more.md").read_text(), "First.\n")

        self.write("demo/more.md", "Second.\n")
        code, output = self.run_build("--check")
        self.assertEqual(code, 1)
        self.assertIn("demo/more.md", output)

    def test_rejects_variables_and_claude_only_text_in_reference_files(self):
        for text, message in (
            ("Run ${CLAUDE_PLUGIN_ROOT}/x.\n", "only in SKILL.md"),
            ("Launch `deep-review:finder`.\n", "Claude-only references remain"),
        ):
            with self.subTest(text=text):
                self.write("demo/more.md", text)
                with self.assertRaises(SystemExit) as caught:
                    self.run_build()
                self.assertIn(message, str(caught.exception.code))

    def test_check_reports_a_file_that_was_never_generated(self):
        self.assertEqual(self.run_build()[0], 0)
        self.write("demo/deep/more.md", "Nested.\n")
        code, output = self.run_build("--check")
        self.assertEqual(code, 1)
        self.assertIn("demo/deep/more.md", output)

    def test_removes_generated_files_whose_source_is_gone(self):
        self.write("demo/more.md", "First.\n")
        self.assertEqual(self.run_build()[0], 0)
        (self.source / "demo/more.md").unlink()

        code, output = self.run_build("--check")
        self.assertEqual(code, 1)
        self.assertIn("demo/more.md", output)
        self.assertTrue((self.target / "demo/more.md").exists())

        self.assertEqual(self.run_build()[0], 0)
        self.assertFalse((self.target / "demo/more.md").exists())
        self.assertTrue((self.target / "demo/SKILL.md").exists())
        self.assertEqual(self.run_build("--check")[0], 0)

    def test_rejects_a_replacement_that_matches_twice(self):
        self.write("demo/more.md", "Same. Same.\n")
        with mock.patch.object(self.build, "SPECIFIC", {"demo/more.md": [("Same.", "New.")]}):
            with self.assertRaises(SystemExit) as caught:
                self.run_build()
        self.assertIn("found 2", str(caught.exception.code))

    def test_rejects_replacements_for_a_missing_file(self):
        with mock.patch.object(self.build, "SPECIFIC", {"demo/gone.md": [("a", "b")]}):
            with self.assertRaises(SystemExit) as caught:
                self.run_build()
        self.assertIn("demo/gone.md", str(caught.exception.code))


if __name__ == "__main__":
    unittest.main()
