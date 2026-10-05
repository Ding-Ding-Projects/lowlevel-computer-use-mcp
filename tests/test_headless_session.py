import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest

import psutil

from lowlevel_computer_use_mcp import winio
from lowlevel_computer_use_mcp.native_win32 import window_station_name
from lowlevel_computer_use_mcp.processes import hidden_subprocess_kwargs


@unittest.skipUnless(sys.platform == "win32", "Windows desktop lifecycle")
class HeadlessSessionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scratch = tempfile.TemporaryDirectory(prefix="lowlevel-session-test-")
        self.output = Path(self.scratch.name) / "child.json"
        self.owner = None
        self.events = []

    def tearDown(self):
        if self.owner is not None:
            if self.owner.poll() is None:
                self.owner.stdin.close()
                try:
                    self.owner.wait(10)
                except subprocess.TimeoutExpired:
                    self.owner.kill()
                    self.owner.wait(5)
            if not self.owner.stdin.closed:
                self.owner.stdin.close()
            self.owner.stdout.close()
            self.owner.stderr.close()
        evidence_root = os.environ.get("LOWLEVEL_SESSION_TEST_RECEIPTS")
        if evidence_root:
            target = Path(evidence_root)
            target.mkdir(parents=True, exist_ok=True)
            child = json.loads(self.output.read_text()) if self.output.exists() else None
            (target / (self._testMethodName + ".json")).write_text(json.dumps({"events": self.events, "child": child}, indent=2), encoding="utf-8")
        self.scratch.cleanup()

    def start(self, timeout=15, stop_reading_after=None):
        self.owner = subprocess.Popen(
            [sys.executable, "-m", "lowlevel_computer_use_mcp.server", "cheap", "session", "--timeout", str(timeout)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", **hidden_subprocess_kwargs(),
        )
        self.lines = queue.Queue()
        def read():
            count = 0
            for line in self.owner.stdout:
                self.lines.put(line)
                count += 1
                if count == stop_reading_after:
                    return
        threading.Thread(target=read, daemon=True).start()
        ready = self.receive()
        self.assertTrue(ready["ok"], ready)
        self.assertEqual(ready["event"], "ready")
        self.desktop = ready["desktop"]["name"]
        self.native_owner_pid = ready["owner_pid"]
        self.native_owner_creation = psutil.Process(self.native_owner_pid).create_time()
        self.assertEqual(ready["desktop"]["full"], window_station_name() + "\\" + self.desktop)

    def receive(self):
        event = json.loads(self.lines.get(timeout=20))
        self.events.append(event)
        return event

    def send(self, tool, arguments=None):
        self.owner.stdin.write(json.dumps({"tool": tool, "arguments": arguments or {}}) + "\n")
        self.owner.stdin.flush()

    def launch(self, duration=30, descendant=False):
        command = subprocess.list2cmdline([sys.executable, str(self.root / "tests/fixtures/headless_child.py"), str(self.output), str(duration)] + (["descendant"] if descendant else []))
        self.send("launch_on_headless_desktop", {"command": command})
        result = self.receive()
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["managed"])
        deadline = time.monotonic() + 5
        while not self.output.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(self.output.exists(), "Child never acknowledged execution")
        child = json.loads(self.output.read_text())
        self.assertTrue(child["start_ack"])
        # Windows virtual-environment executables can be redirector parents.
        self.assertIn(result["pid"], [child["pid"], child["parent_pid"]])
        self.assertEqual(child["station"], window_station_name())
        self.assertEqual(child["desktop"], self.desktop)
        self.child = child
        return result

    def assert_cleanup(self, reason):
        result = self.receive()
        self.assertEqual(result["event"], "cleanup", result)
        self.assertEqual(result["reason"], reason)
        self.assertTrue(result["children_gone"])
        self.assertEqual(self.owner.wait(10), 0)
        if hasattr(self, "child"):
            self.assertFalse(psutil.pid_exists(self.child["pid"]), "Owned child survived teardown")
        with self.assertRaisesRegex(winio.WinIOError, "OpenDesktopW"):
            winio.list_desktop_windows(self.desktop)

    def test_child_executes_on_actual_station_and_eof_cleans(self):
        self.start()
        self.launch()
        self.owner.stdin.close()
        self.assert_cleanup("eof")

    def test_timeout_cleans_live_child(self):
        self.start(3)
        self.launch()
        self.assert_cleanup("timeout")

    def test_explicit_close_cleans_live_child(self):
        self.start()
        self.launch()
        self.send("close")
        self.assert_cleanup("closed")

    def test_natural_child_exit_records_output(self):
        self.start()
        result = self.launch(0)
        deadline = time.monotonic() + 5
        while psutil.pid_exists(self.child["pid"]) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(json.loads(self.output.read_text())["completed"])
        self.send("headless_process_status", {"pid": result["pid"]})
        status = self.receive()
        self.assertTrue(status["exited"], status)
        self.assertEqual(status["exit_code"], 0)
        self.send("close")
        self.assert_cleanup("closed")

    def test_foreign_desktop_is_rejected(self):
        self.start()
        self.send("list_headless_windows", {"name": "Default"})
        error = self.receive()
        self.assertFalse(error["ok"])
        self.assertIn("owned desktop", error["error"])
        cleanup = self.receive()
        self.assertTrue(cleanup["children_gone"])
        self.assertEqual(self.owner.wait(10), 1)

    def test_descendant_is_owned_after_root_exits(self):
        self.start()
        self.launch(0, descendant=True)
        output = self.output.with_suffix(".descendant.json")
        deadline = time.monotonic() + 5
        while not output.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(output.exists())
        descendant = json.loads(output.read_text())
        self.assertEqual(descendant["desktop"], self.desktop)
        self.assertTrue(psutil.pid_exists(descendant["pid"]))
        self.events.append({"descendant": descendant})
        self.send("close")
        self.assert_cleanup("closed")
        self.assertFalse(psutil.pid_exists(descendant["pid"]))

    def test_stalled_stdout_reader_cannot_extend_child_lifetime(self):
        self.start(3, stop_reading_after=2)
        began = time.monotonic()
        self.launch()
        # This is below the request and response bounds but fills a Windows pipe.
        request = {"tool": "list_headless_windows", "arguments": {}, "id": "x" * 60000}
        payload = json.dumps(request) + "\n"
        self.assertLess(len(payload.encode()), 65536)
        self.owner.stdin.write(payload)
        self.owner.stdin.flush()
        deadline = began + 9  # 3 second session, 5 second cleanup, bounded drain.
        while self.owner.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        child_alive = psutil.pid_exists(self.child["pid"])
        self.events.append({"stalled_reader": True, "elapsed": time.monotonic() - began,
                            "request_bytes": len(payload.encode()),
                            "owner_exit": self.owner.poll(), "child_alive": child_alive})
        self.assertIsNotNone(self.owner.poll(), "Stopped stdout reader kept session owner alive")
        self.assertFalse(child_alive, "Stopped stdout reader kept owned child alive")
        self.assertFalse(psutil.pid_exists(self.child["parent_pid"]), "Launch parent survived")
        self.assertFalse(psutil.pid_exists(self.native_owner_pid), "Native job owner survived")
        with self.assertRaisesRegex(winio.WinIOError, "OpenDesktopW"):
            winio.list_desktop_windows(self.desktop)
        self.events.append({"desktop_absent": True, "owned_processes_absent": True,
                            "native_owner_pid": self.native_owner_pid,
                            "native_owner_creation_time": self.native_owner_creation,
                            "native_owner_absent": True})


if __name__ == "__main__":
    unittest.main()
