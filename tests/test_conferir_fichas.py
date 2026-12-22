import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


SCRIPT = Path(__file__).resolve().parents[1] / "pipeline" / "conferir_fichas.py"


class NoteDirectoryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.notes = self.base / "fichamentos"

    def run_check(self):
        return subprocess.run(
            [sys.executable, "-I", "-X", "utf8", SCRIPT, self.base],
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def assert_no_notes(self):
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nenhuma ficha .md", result.stderr)
        self.assertIn(str(self.notes), result.stderr)
        self.assertEqual(result.stdout, "")

    def test_missing_notes_directory(self):
        self.assert_no_notes()

    def test_empty_notes_directory(self):
        self.notes.mkdir()
        self.assert_no_notes()

    def test_note_with_matching_transcript(self):
        self.notes.mkdir()
        (self.notes / "demo.md").write_text("Início [00:01]\n", encoding="utf-8")
        transcripts = self.base / "transcricoes"
        transcripts.mkdir()
        (transcripts / "demo-pt.txt").write_text("[00:01] Início\n", encoding="utf-8")
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1 fichas conferidas; 0 suspeitas")
