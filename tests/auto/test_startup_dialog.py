"""Automated tests for StartupDialog, port scanning, clean-session history mode, and download path fallback."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

import config
from gui.startup_dialog import (
     find_first_free_port,
    is_tcp_port_available,
    load_saved_usernames,
    scan_busy_ports,
)
from tests.helpers import get_free_tcp_port, get_free_udp_port

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _offscreen_env() -> dict:
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run_offscreen_python(script: str, timeout: float = 15.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        cwd=PROJECT_ROOT,
        env=_offscreen_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )


class TestStartupDialogAndCleanSession(unittest.TestCase):
    """Covers StartupDialog UX/validation, port scanner, retry loop, and persist_history=False."""

    def test_port_scanner_detects_busy_and_picks_free_port(self) -> None:
        busy_port = get_free_tcp_port()
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            blocker.bind(("0.0.0.0", busy_port))
            blocker.listen(2)

            self.assertFalse(is_tcp_port_available(busy_port))
            busy_list = scan_busy_ports(max(1, busy_port - 1), min(65535, busy_port + 1))
            self.assertIn(busy_port, busy_list)

            suggested = find_first_free_port(busy_port)
            self.assertNotEqual(suggested, busy_port)
            self.assertTrue(is_tcp_port_available(suggested))
        finally:
            blocker.close()

    def test_load_saved_usernames_sorted_by_recent_mtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            alice_path = os.path.join(tmpdir, "Alice.json")
            bob_path = os.path.join(tmpdir, "Bob.json")
            with open(alice_path, "w", encoding="utf-8") as f:
                f.write("{}")
            os.utime(alice_path, (1000.0, 1000.0))

            with open(bob_path, "w", encoding="utf-8") as f:
                f.write("{}")
            os.utime(bob_path, (2000.0, 2000.0))

            names = load_saved_usernames(tmpdir)
            self.assertEqual(names, ["Bob", "Alice"])

    def test_resolve_download_dir_fallback_on_permission_error(self) -> None:
        with tempfile.TemporaryDirectory() as writable_base:
            chosen = config.resolve_download_dir(writable_base)
            self.assertEqual(chosen, os.path.join(writable_base, "downloads"))

        with mock.patch("tempfile.mkstemp", side_effect=PermissionError("Read-only folder")):
            with tempfile.TemporaryDirectory() as fake_home:
                with mock.patch("os.path.expanduser", return_value=fake_home):
                    fallback = config.resolve_download_dir("C:\\Program Files\\ReadOnlyFake")
                    self.assertEqual(fallback, os.path.join(fake_home, "Downloads", "LANChat"))
                    self.assertTrue(os.path.isdir(fallback))

    def test_startup_dialog_validation_and_port_picker_offscreen(self) -> None:
        busy_port = get_free_tcp_port()
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            blocker.bind(("0.0.0.0", busy_port))
            blocker.listen(2)

            with tempfile.TemporaryDirectory() as tmpdir:
                with open(os.path.join(tmpdir, "Alice.json"), "w", encoding="utf-8") as f:
                    f.write("{}")

                child_script = f"""
                import sys
                from PyQt6.QtWidgets import QApplication
                import config
                config.HISTORY_DIR = {tmpdir!r}
                from gui.startup_dialog import StartupDialog

                app = QApplication(sys.argv)
                dlg = StartupDialog(
                    local_ip="192.168.1.10",
                    scan_range=({max(1, busy_port - 1)}, {min(65535, busy_port + 1)}),
                )

                # 1. Saved profile loaded, but empty initial text keeps Start button disabled
                items = [dlg.combo_username.itemText(i) for i in range(dlg.combo_username.count())]
                assert "Alice" in items, f"items={{items}}"
                assert dlg.btn_start.isEnabled() is False

                # 2. Busy list displays occupied port
                busy_texts = [dlg.busy_list.item(i).text() for i in range(dlg.busy_list.count())]
                assert any(str({busy_port}) in t for t in busy_texts), f"busy_texts={{busy_texts}}"

                # 3. Entering valid name + busy port disables Start button
                dlg.combo_username.setEditText("Alice|Test")
                dlg.spin_port.setValue({busy_port})
                app.processEvents()
                assert dlg.btn_start.isEnabled() is False
                assert "bận" in dlg.lbl_port_badge.text()

                # 4. Clicking Pick Free Port switches to available port & enables Start
                dlg.btn_pick_free.click()
                app.processEvents()
                assert dlg.spin_port.value() != {busy_port}
                assert dlg.btn_start.isEnabled() is True
                assert "khả dụng" in dlg.lbl_port_badge.text()

                # 5. Clean-session checkbox sets persist_history=False & sanitizes '|'
                dlg.chk_no_history.setChecked(True)
                dlg.btn_start.click()
                cfg = dlg.result_config
                assert cfg is not None
                assert cfg.username == "Alice_Test", f"username={{cfg.username}}"
                assert cfg.persist_history is False
                print("DIALOG_VALIDATION_OK", flush=True)
                """
                res = _run_offscreen_python(child_script)

            self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
            self.assertIn("DIALOG_VALIDATION_OK", res.stdout)
        finally:
            blocker.close()

    def test_clean_session_neither_loads_old_history_nor_overwrites_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            alice_history_file = os.path.join(tmpdir, "Alice.json")
            original_data = {
                "Bob": [
                    {"kind": "text", "sender": "Bob", "text": "Tin nhắn cũ 1", "time": "09:00", "is_me": False},
                    {"kind": "text", "sender": "Alice", "text": "Tin nhắn cũ 2", "time": "09:01", "is_me": True},
                ]
            }
            with open(alice_history_file, "w", encoding="utf-8") as f:
                json.dump(original_data, f, ensure_ascii=False)

            child_script = f"""
            import sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}
            from gui.main_window import MainWindow

            app = QApplication(sys.argv)
            win = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5055, persist_history=False)

            # Old history must NOT be loaded in clean session
            assert len(win.chat_history.get("Bob", [])) == 0

            # New incoming message works in RAM during session
            win.sig_chat_message_received.emit("Bob", "Tin nhắn demo mới")
            app.processEvents()
            assert len(win.chat_history["Bob"]) == 1

            win.close()
            app.processEvents()
            print("CLEAN_SESSION_OK", flush=True)
            """
            res = _run_offscreen_python(child_script)
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
            self.assertIn("CLEAN_SESSION_OK", res.stdout)

            with open(alice_history_file, "r", encoding="utf-8") as f:
                after_data = json.load(f)
            self.assertEqual(after_data, original_data)

    def test_interactive_retry_loop_on_port_race_condition(self) -> None:
        busy_port = get_free_tcp_port()
        free_port = get_free_tcp_port()
        while free_port == busy_port:
            free_port = get_free_tcp_port()
        udp_port = get_free_udp_port()

        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            blocker.bind(("0.0.0.0", busy_port))
            blocker.listen(2)

            with tempfile.TemporaryDirectory() as tmpdir:
                child_script = f"""
                import sys
                from PyQt6.QtCore import QTimer
                from PyQt6.QtWidgets import QDialog
                import config
                config.DEFAULT_UDP_PORT = {udp_port}
                config.HISTORY_DIR = {tmpdir!r}

                from gui.startup_dialog import StartupConfig, StartupDialog
                from gui.main_window import MainWindow

                calls = []
                def _fake_exec(self):
                    idx = len(calls)
                    calls.append(self.lbl_err_text.text())
                    if idx == 0:
                        # Simulate race condition: port became busy right after dialog accepted
                        self._result_config = StartupConfig("Alice", {busy_port}, False)
                        return QDialog.DialogCode.Accepted
                    else:
                        assert self.error_banner.isHidden() is False
                        assert "{busy_port}" in self.lbl_err_text.text()
                        self._result_config = StartupConfig("Alice", {free_port}, False)
                        return QDialog.DialogCode.Accepted

                StartupDialog.exec = _fake_exec

                orig_show = MainWindow.show
                def _auto_close_show(self):
                    orig_show(self)
                    print(f"MAIN_SHOWN:{{self.username}}:{{self.my_tcp_port}}", flush=True)
                    QTimer.singleShot(120, self.close)
                MainWindow.show = _auto_close_show

                import app
                sys.argv = ["app.py", "--broadcast", "127.0.0.1"]
                try:
                    app.main()
                except SystemExit as exc:
                    assert exc.code == 0, f"exit={{exc.code}}"
                assert len(calls) == 2, f"calls={{calls}}"
                print("INTERACTIVE_RETRY_OK", flush=True)
                """
                res = _run_offscreen_python(child_script, timeout=15.0)

            self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
            self.assertIn(f"MAIN_SHOWN:Alice:{free_port}", res.stdout)
            self.assertIn("INTERACTIVE_RETRY_OK", res.stdout)
        finally:
            blocker.close()


if __name__ == "__main__":
    unittest.main()
