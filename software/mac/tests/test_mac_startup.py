import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_runner import Workbench
from experiment_server import Server, console_identity, console_is_running


class StartupIdentityTests(unittest.TestCase):
    def test_only_same_source_and_data_instance_can_be_reopened(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            wb = Workbench(root)
            self.addCleanup(wb.shutdown)
            with Server(0, wb) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    url = server.origin + "/"
                    self.assertTrue(console_is_running(url, console_identity(root)))
                    self.assertFalse(console_is_running(url, console_identity(root / "other-records")))
                    with patch("experiment_server.PROJECT", root / "other-version"):
                        self.assertFalse(console_is_running(url, console_identity(root)))
                    # Running process retains its captured identity after a source edit.
                    with patch("experiment_server.WEB", root / "edited-host" / "web"):
                        self.assertFalse(console_is_running(url, console_identity(root)))
                finally:
                    server.shutdown()
                    thread.join()
