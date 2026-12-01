import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_archive import choose_folder


class MacFolderTests(unittest.TestCase):
    def choose(self, result):
        with patch("experiment_archive.sys.platform", "darwin"), patch(
                "experiment_archive.subprocess.run", return_value=result) as run:
            path = choose_folder(Path('/tmp/中文 "目录"'))
            self.assertEqual(run.call_args.args[0][-1], '/tmp/中文 "目录"')
            return path

    def test_native_selection_preserves_spaces_and_unicode(self):
        self.assertEqual(self.choose(subprocess.CompletedProcess([], 0, "/tmp/中文 文件夹/\n", "")),
                         Path("/tmp/中文 文件夹").resolve())

    def test_cancel_is_not_an_error(self):
        self.assertIsNone(self.choose(subprocess.CompletedProcess([], 0, "\n", "")))

    def test_native_failure_is_reported(self):
        with self.assertRaisesRegex(OSError, "窗口"):
            self.choose(subprocess.CompletedProcess([], 1, "", "dialog failed"))
