"""Automated offscreen GUI and startup port-conflict tests (4 TCs)."""

import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

from tests.helpers import get_free_tcp_port, get_free_udp_port

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _offscreen_env() -> dict:
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run_offscreen_python(script: str, timeout: float = 12.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        cwd=PROJECT_ROOT,
        env=_offscreen_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )


def _launch_offscreen_python(script: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", textwrap.dedent(script)],
        cwd=PROJECT_ROOT,
        env=_offscreen_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )


class TestAppLifecycleAndGUI(unittest.TestCase):
    """Startup port-conflict handling (TC-BRF-049, TC-EDG-003) and typing safety (TC-BRF-022, 023)."""

    def test_tc_brf_049_tcp_port_conflict_no_ghost_broadcast_and_clean_exit(self) -> None:
        tcp_port = get_free_tcp_port()
        udp_port = get_free_udp_port()

        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        sniffer = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sniffer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            blocker.bind(("0.0.0.0", tcp_port))
            blocker.listen(5)
            sniffer.bind(("127.0.0.1", udp_port))
            sniffer.settimeout(0.15)

            with tempfile.TemporaryDirectory() as tmpdir:
                child_script = f"""
                import sys, time
                from PyQt6.QtWidgets import QMessageBox
                import config
                config.DEFAULT_UDP_PORT = {udp_port}
                config.HISTORY_DIR = {tmpdir!r}

                from gui.main_window import MainWindow
                def _spy_show(self):
                    print("WINDOW_SHOWN", flush=True)
                MainWindow.show = _spy_show

                def _spy_critical(parent, title, text, *args, **kwargs):
                    print("CRITICAL_SHOWN:" + str(title), flush=True)
                    time.sleep(0.5)
                    return QMessageBox.StandardButton.Ok
                QMessageBox.critical = _spy_critical

                import app
                sys.argv = [
                    "app.py",
                    "--name", "GhostPeer",
                    "--port", "{tcp_port}",
                    "--broadcast", "127.0.0.1",
                ]
                app.main()
                """
                proc = _launch_offscreen_python(child_script)
                ghost_packets = []
                deadline = time.monotonic() + 10.0
                try:
                    while time.monotonic() < deadline:
                        try:
                            data, _addr = sniffer.recvfrom(2048)
                            if b"GhostPeer" in data:
                                ghost_packets.append(data)
                        except socket.timeout:
                            pass
                        if proc.poll() is not None:
                            break

                    # Quick final drain after process exit
                    sniffer.settimeout(0.05)
                    for _ in range(3):
                        try:
                            data, _addr = sniffer.recvfrom(2048)
                            if b"GhostPeer" in data:
                                ghost_packets.append(data)
                        except socket.timeout:
                            break

                    out, err = proc.communicate(timeout=5.0)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=3.0)

            self.assertEqual(proc.returncode, 1, f"stdout={out!r}, stderr={err!r}")
            self.assertIn("CRITICAL_SHOWN:", out)
            self.assertNotIn("WINDOW_SHOWN", out)
            self.assertEqual(
                ghost_packets,
                [],
                f"Expected 0 ghost UDP HELLO packets on port conflict, got {ghost_packets}",
            )
        finally:
            sniffer.close()
            blocker.close()

    def test_tc_edg_003_udp_port_conflict_no_ghost_broadcast_and_releases_tcp(self) -> None:
        tcp_port = get_free_tcp_port()
        udp_port = get_free_udp_port()

        udp_blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            udp_blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)

        try:
            udp_blocker.bind(("", udp_port))

            with tempfile.TemporaryDirectory() as tmpdir:
                child_script = f"""
                import socket, sys
                from PyQt6.QtWidgets import QMessageBox
                import config
                config.DEFAULT_UDP_PORT = {udp_port}
                config.HISTORY_DIR = {tmpdir!r}

                from gui.main_window import MainWindow
                def _spy_show(self):
                    print("WINDOW_SHOWN", flush=True)
                MainWindow.show = _spy_show

                def _spy_critical(parent, title, text, *args, **kwargs):
                    released = False
                    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                        probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    try:
                        probe.bind(("0.0.0.0", {tcp_port}))
                        released = True
                    except OSError:
                        released = False
                    finally:
                        probe.close()
                    print(f"TCP_RELEASED_BEFORE_DIALOG={{released}}", flush=True)
                    print("CRITICAL_SHOWN:" + str(title), flush=True)
                    return QMessageBox.StandardButton.Ok
                QMessageBox.critical = _spy_critical

                import app
                sys.argv = [
                    "app.py",
                    "--name", "GhostUdp",
                    "--port", "{tcp_port}",
                    "--broadcast", "127.0.0.1",
                ]
                app.main()
                """
                res = _run_offscreen_python(child_script, timeout=12.0)

            self.assertEqual(res.returncode, 1, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
            self.assertIn("CRITICAL_SHOWN:", res.stdout)
            self.assertNotIn("WINDOW_SHOWN", res.stdout)
            self.assertIn("TCP_RELEASED_BEFORE_DIALOG=True", res.stdout)
        finally:
            udp_blocker.close()

    def test_tc_brf_022_no_interruption_while_typing_active_partner(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            bob = PeerInfo(name="Bob", ip="127.0.0.1", tcp_port=5002, status="online")
            window.sig_peer_updated.emit(bob)
            qt_app.processEvents()

            window.on_peer_selected("Bob")
            qt_app.processEvents()

            draft = "Mình đang viết dở đoạn này"
            window.composer.set_text(draft)
            cursor = window.composer.text_input.textCursor()
            cursor.setPosition(10)
            window.composer.text_input.setTextCursor(cursor)
            window.composer.focus_input()
            qt_app.processEvents()

            for i in range(1, 4):
                window.sig_chat_message_received.emit("Bob", f"Tin nhắn {{i}} từ Bob")
            qt_app.processEvents()

            assert len(window.chat_history["Bob"]) == 3, f"history={{len(window.chat_history['Bob'])}}"
            assert len(window._displayed_items) == 3, f"displayed={{len(window._displayed_items)}}"
            assert window.composer.text() == draft, f"draft={{window.composer.text()!r}}"
            assert window.composer.text_input.textCursor().position() == 10, (
                f"cursor={{window.composer.text_input.textCursor().position()}}"
            )
            assert window.current_partner is not None and window.current_partner.name == "Bob"

            window.close()
            qt_app.processEvents()
            print("BRF_022_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=12.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("BRF_022_OK", res.stdout)

    def test_tc_brf_023_no_interruption_while_typing_other_peer(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            bob = PeerInfo(name="Bob", ip="127.0.0.1", tcp_port=5002, status="online")
            charlie = PeerInfo(name="Charlie", ip="127.0.0.1", tcp_port=5003, status="online")
            window.sig_peer_updated.emit(bob)
            window.sig_peer_updated.emit(charlie)
            qt_app.processEvents()

            window.on_peer_selected("Bob")
            qt_app.processEvents()

            draft = "Đang nhắn cho Bob"
            window.composer.set_text(draft)
            cursor = window.composer.text_input.textCursor()
            cursor.setPosition(6)
            window.composer.text_input.setTextCursor(cursor)
            window.composer.focus_input()
            qt_app.processEvents()

            window.sig_chat_message_received.emit("Charlie", "Charlie ping 1")
            window.sig_chat_message_received.emit("Charlie", "Charlie ping 2")
            qt_app.processEvents()

            assert window.current_partner is not None and window.current_partner.name == "Bob"
            assert window.composer.text() == draft, f"draft={{window.composer.text()!r}}"
            assert window.composer.text_input.textCursor().position() == 6, (
                f"cursor={{window.composer.text_input.textCursor().position()}}"
            )
            assert window.unread_counts["Charlie"] == 2, f"unread={{window.unread_counts['Charlie']}}"
            assert len(window.chat_history["Charlie"]) == 2

            window.close()
            qt_app.processEvents()
            print("BRF_023_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=12.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("BRF_023_OK", res.stdout)


if __name__ == "__main__":
    unittest.main()
