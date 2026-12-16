import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


SCRIPT = Path(__file__).resolve().parents[1] / "pipeline" / "baixar.sh"


class SubtitleDownloadTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        self.subs = self.root / "subs"
        self.subs.mkdir()
        self.dates = self.root / "datas.tsv"
        self.calls = self.root / "calls.log"
        (self.root / "lista-videos.tsv").write_text(
            "done-clip01\t1\t2\tDone\nretry-clip1\t1\t2\tRetry\n", encoding="utf-8"
        )
        self.env = {
            "HOME": str(self.root),
            "PATH": os.pathsep.join((str(bin_dir), os.defpath)),
        }
        self.stub(bin_dir / "sleep", "#!/bin/sh\nexit 0\n")
        self.stub(bin_dir / "yt-dlp", """#!/bin/bash
id=${!#}
id=${id##*/}
printf '%s\\n' "$id" >> calls.log
case "$DOWNLOAD_RESULT" in
  fail) exit 1 ;;
  fail_with_date) printf '20260612\\n'; exit 1 ;;
esac
printf 'WEBVTT\\n' > "subs/$id.en.vtt"
printf '20260612\\n'
""")

    def stub(self, path, text):
        path.write_text(text, encoding="utf-8")
        path.chmod(0o700)

    def download(self, result):
        subprocess.run(
            ["bash", str(SCRIPT), "1", "2"],
            cwd=self.root,
            env=dict(self.env, DOWNLOAD_RESULT=result),
            check=True,
            timeout=10,
        )

    def test_failed_video_is_retried_without_rewriting_valid_rows(self):
        self.dates.write_text("done-clip01\t20260601\n", encoding="utf-8")
        self.download("fail")
        self.assertEqual(self.dates.read_text(), "done-clip01\t20260601\nretry-clip1\tERRO\n")
        self.assertFalse((self.subs / "retry-clip1.en.vtt").exists())

        self.download("success")
        self.assertEqual(self.dates.read_text(), "done-clip01\t20260601\nretry-clip1\t20260612\n")
        self.assertTrue((self.subs / "retry-clip1.en.vtt").is_file())
        self.assertEqual(self.calls.read_text().splitlines(), ["retry-clip1", "retry-clip1"])

        self.download("success")
        self.assertEqual(self.calls.read_text().splitlines(), ["retry-clip1", "retry-clip1"])

    def test_repeated_failures_keep_one_row_even_if_downloader_prints_a_date(self):
        self.dates.write_text("done-clip01\t20260601\n", encoding="utf-8")
        self.download("fail")
        self.download("fail_with_date")
        self.assertEqual(self.dates.read_text(), "done-clip01\t20260601\nretry-clip1\tERRO\n")
        self.assertEqual(self.calls.read_text().splitlines(), ["retry-clip1", "retry-clip1"])
