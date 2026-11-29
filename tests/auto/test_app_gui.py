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
    """Startup port-conflict handling (TC-BRF-049, TC-EDG-003), typing safety (TC-BRF-022, 023), HTML/XSS (TC-EDG-009, 053), status (TC-EDG-013), and huge text guard (TC-EDG-054)."""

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

    def test_tc_edg_009_html_in_username_rendered_as_plain_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import sys
            from PyQt6.QtCore import Qt
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow

            qt_app = QApplication(sys.argv)
            window = MainWindow(
                username="<font color=red>Admin</font>",
                my_ip="127.0.0.1",
                my_tcp_port=5001,
            )
            window.show()
            qt_app.processEvents()

            meta_text = window.welcome_view.lbl_meta.text()
            assert "&lt;font color=red&gt;Admin&lt;/font&gt;" in meta_text, f"meta={{meta_text!r}}"
            assert "<font color=red>" not in meta_text, f"raw html leaked in meta={{meta_text!r}}"

            assert window.lbl_username.textFormat() == Qt.TextFormat.PlainText
            assert window.lbl_username.text() == "<font color=red>Admin</font>"
            assert window.lbl_chat_title.textFormat() == Qt.TextFormat.PlainText
            assert window.lbl_empty_peers.textFormat() == Qt.TextFormat.PlainText

            peer_name = "<b>Bob</b>"
            bob = PeerInfo(name=peer_name, ip="127.0.0.1", tcp_port=5002, status="online")
            window.sig_peer_updated.emit(bob)
            qt_app.processEvents()

            peer_w = window._peer_widgets[peer_name]
            assert peer_w.lbl_name.textFormat() == Qt.TextFormat.PlainText
            assert peer_w.lbl_preview.textFormat() == Qt.TextFormat.PlainText
            assert "&lt;b&gt;Bob&lt;/b&gt;" in peer_w.toolTip(), f"tooltip={{peer_w.toolTip()!r}}"

            window.on_peer_selected(peer_name)
            window.sig_chat_message_received.emit(peer_name, "<font color=red>Hi</font>")
            qt_app.processEvents()

            bubble = window._displayed_items[-1][1]
            assert bubble.lbl_sender is not None
            assert bubble.lbl_sender.textFormat() == Qt.TextFormat.PlainText

            toast = window.toast_manager.show_toast(peer_name, "<font color=red>Alert</font>")
            assert toast.lbl_title.textFormat() == Qt.TextFormat.PlainText
            assert toast.lbl_msg.textFormat() == Qt.TextFormat.PlainText

            window.drop_overlay.set_context(peer_name, 1)
            assert window.drop_overlay.lbl_sub.textFormat() == Qt.TextFormat.PlainText

            row = window.transfer_tray.register_outbound("<b>f.txt</b>", 10, "")
            assert row.lbl_title.textFormat() == Qt.TextFormat.PlainText
            assert row.lbl_meta.textFormat() == Qt.TextFormat.PlainText
            assert "&lt;b&gt;f.txt&lt;/b&gt;" in row.lbl_title.toolTip(), f"row tooltip={{row.lbl_title.toolTip()!r}}"

            window.close()
            qt_app.processEvents()
            print("EDG_009_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=12.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("EDG_009_OK", res.stdout)

    def test_tc_edg_013_unknown_udp_status_rejected_and_gui_consistent(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow
            from network.protocol import parse_hello_packet

            assert parse_hello_packet("HELLO|Rogue|5099|busy", "127.0.0.1") is None
            parsed_upper = parse_hello_packet("HELLO|Rogue|5099|ONLINE", "127.0.0.1")
            assert parsed_upper is not None and parsed_upper.status == "online"

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            rogue = PeerInfo(name="Rogue", ip="127.0.0.1", tcp_port=5099, status="busy")
            window.sig_peer_updated.emit(rogue)
            qt_app.processEvents()
            window.on_peer_selected("Rogue")
            qt_app.processEvents()

            pw = window._peer_widgets["Rogue"]
            assert "(Online)" in pw.toolTip(), f"tooltip={{pw.toolTip()!r}}"
            assert window.lbl_chat_status_pill.text() == "Online", f"pill={{window.lbl_chat_status_pill.text()!r}}"

            window.close()
            qt_app.processEvents()
            print("EDG_013_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=12.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("EDG_013_OK", res.stdout)

    def test_tc_edg_053_html_xss_and_url_regex_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import sys
            from PyQt6.QtGui import QTextDocument
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}

            from gui.widgets.chat_bubble import _format_message_html
            from gui.widgets.log_drawer import SystemLogDrawer

            qt_app = QApplication(sys.argv)
            payload = '<script>alert(1)</script><img src=x onerror=alert(1)><b>InDam</b> <a href="http://evil.com">Click</a>'
            rendered = _format_message_html(payload, "#2563EB")

            doc = QTextDocument()
            doc.setHtml(rendered)
            assert doc.toPlainText() == payload, f"plain={{doc.toPlainText()!r}}"

            anchors = []
            bold_texts = []
            block = doc.begin()
            while block.isValid():
                it = block.begin()
                while not it.atEnd():
                    frag = it.fragment()
                    if frag.isValid():
                        cf = frag.charFormat()
                        if cf.isAnchor():
                            anchors.append((frag.text(), cf.anchorHref()))
                        if cf.fontWeight() > 500:
                            bold_texts.append(frag.text())
                    it += 1
                block = block.next()

            assert bold_texts == [], f"bold={{bold_texts!r}}"
            assert anchors == [("http://evil.com", "http://evil.com")], f"anchors={{anchors!r}}"

            drawer = SystemLogDrawer()
            drawer.append_log(payload, level="info")
            assert payload in drawer.log_view.toPlainText()
            print("EDG_053_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=12.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("EDG_053_OK", res.stdout)

    def test_tc_edg_054_huge_message_blocked_without_ui_freeze(self) -> None:
        tcp_port = get_free_tcp_port()
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import socket, sys, time
            from PyQt6.QtCore import QMimeData
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}
            config.DOWNLOAD_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow
            from network.protocol import pack_msg
            from network.tcp_receiver import TCPServer

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            srv = TCPServer(
                bind_ip="127.0.0.1",
                tcp_port={tcp_port},
                on_message_received=lambda s, t: window.sig_chat_message_received.emit(s, t),
            )
            srv.start()
            assert srv.wait_ready(2.0) is None

            try:
                bob = PeerInfo(name="Bob", ip="127.0.0.1", tcp_port={tcp_port}, status="online")
                window.sig_peer_updated.emit(bob)
                qt_app.processEvents()
                window.on_peer_selected("Bob")
                qt_app.processEvents()

                t0 = time.perf_counter()
                window.composer.set_text("A" * 500_000)
                qt_app.processEvents()
                assert window.composer.text() == ""
                assert any(t._title == "Tin nhắn quá dài" for t in window.toast_manager._toasts)

                mime = QMimeData()
                mime.setText("A" * 500_000)
                window.composer.text_input.insertFromMimeData(mime)
                qt_app.processEvents()
                assert window.composer.text() == ""
                assert (time.perf_counter() - t0) < 2.0

                # 500 KB exceeds MAX_MSG_BYTES (64 KB) and must be rejected at socket layer
                with socket.create_connection(("127.0.0.1", {tcp_port}), timeout=3.0) as c:
                    c.sendall(pack_msg("Bob", "A" * 500_000))
                time.sleep(0.15)
                qt_app.processEvents()
                assert len(window.chat_history.get("Bob", [])) == 0

                # 30 KB (< 64 KB, > MAX_MESSAGE_CHARS=10000) must be truncated cleanly without freeze
                t1 = time.perf_counter()
                with socket.create_connection(("127.0.0.1", {tcp_port}), timeout=3.0) as c:
                    c.sendall(pack_msg("Bob", "B" * 30_000))
                deadline = time.monotonic() + 3.0
                while time.monotonic() < deadline:
                    qt_app.processEvents()
                    if len(window.chat_history.get("Bob", [])) == 1:
                        break
                    time.sleep(0.02)
                assert len(window.chat_history.get("Bob", [])) == 1
                saved = window.chat_history["Bob"][0]["text"]
                assert "Đã rút gọn" in saved and len(saved) < 10_200
                assert (time.perf_counter() - t1) < 3.0
            finally:
                srv.stop()
                window.close()
                qt_app.processEvents()
            print("EDG_054_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=15.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("EDG_054_OK", res.stdout)

    def test_video_mp4_inline_player_in_file_bubble(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import os, sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}
            config.DOWNLOAD_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow
            from gui.theme import DARK_PALETTE
            from gui.widgets.chat_bubble import FileBubbleWidget
            from gui.widgets.video_player import (
                InlineVideoPlayerWidget,
                format_duration_ms,
                is_multimedia_available,
                is_playable_video,
            )

            assert is_playable_video("clip.mp4") is True
            assert is_playable_video("CLIP.MP4") is True
            assert is_playable_video("doc.pdf") is False
            assert format_duration_ms(-100) == "00:00"
            assert format_duration_ms(0) == "00:00"
            assert format_duration_ms(65_000) == "01:05"
            assert format_duration_ms(3_661_000) == "1:01:01"
            assert is_multimedia_available() is True

            mp4_path = os.path.join({tmpdir!r}, "sample.mp4")
            txt_path = os.path.join({tmpdir!r}, "note.txt")
            with open(mp4_path, "wb") as f:
                f.write(b"\\x00\\x00\\x00\\x18ftypmp42")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("hello")

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            bob = PeerInfo(name="Bob", ip="127.0.0.1", tcp_port=5002, status="online")
            window.sig_peer_updated.emit(bob)
            qt_app.processEvents()
            window.on_peer_selected("Bob")
            qt_app.processEvents()

            window.sig_file_transfer_finished.emit(
                "dl-txt-1", "download", "Bob", "note.txt", True, "Saved", txt_path
            )
            qt_app.processEvents()
            txt_bubble = window._displayed_items[-1][1]
            assert isinstance(txt_bubble, FileBubbleWidget)
            assert txt_bubble.btn_play_video.isHidden() is True

            window.chat_history["Bob"].append({{
                "kind": "file",
                "transfer_id": "dl-mp4-1",
                "sender": "Bob",
                "filename": "sample.mp4",
                "total_bytes": 16,
                "local_path": mp4_path,
                "status": "sending",
                "detail": "",
                "time": "12:00:00",
                "ts": 1.0,
                "is_me": False,
            }})
            window._reload_chat_display_for_current_partner()
            qt_app.processEvents()
            mp4_bubble = window._displayed_items[-1][1]
            assert isinstance(mp4_bubble, FileBubbleWidget)
            assert mp4_bubble.btn_play_video.isHidden() is True

            mp4_bubble.update_status("success", local_path=mp4_path)
            qt_app.processEvents()
            assert mp4_bubble.btn_play_video.isHidden() is False
            assert mp4_bubble.btn_play_video.text() == "Phát"

            mp4_bubble.btn_play_video.click()
            qt_app.processEvents()
            assert isinstance(mp4_bubble._video_player, InlineVideoPlayerWidget)
            assert mp4_bubble.btn_play_video.text() == "Ẩn video"

            mp4_bubble.apply_theme(DARK_PALETTE)
            qt_app.processEvents()

            window._clear_chat_canvas()
            qt_app.processEvents()
            assert mp4_bubble._video_player is None
            assert mp4_bubble.btn_play_video.text() == "Phát"

            window.close()
            qt_app.processEvents()
            print("VIDEO_PLAYER_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=15.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("VIDEO_PLAYER_OK", res.stdout)

    def test_slash_commands_and_welcome_command_bar(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            child_script = f"""
            import os, sys
            from PyQt6.QtWidgets import QApplication
            import config
            config.HISTORY_DIR = {tmpdir!r}
            config.DOWNLOAD_DIR = {tmpdir!r}

            from core.models import PeerInfo
            from gui.main_window import MainWindow

            qt_app = QApplication(sys.argv)
            window = MainWindow(username="Alice", my_ip="127.0.0.1", my_tcp_port=5001)
            window.show()
            qt_app.processEvents()

            sent_msgs = []
            sent_files = []
            status_changes = []
            window.send_message_callback = lambda t, m: sent_msgs.append((t, m)) or True
            window.send_file_callback = lambda t, p, transfer_id=None: sent_files.append((t, p))
            window.status_change_callback = lambda s: status_changes.append(s)

            # 1. WelcomeView bar has fixed '/' label and placeholder
            assert window.welcome_view.lbl_slash.text() == "/"
            assert window.welcome_view.cmd_input.placeholderText() == "help để xem danh sách lệnh"
            assert window.chat_stack.currentIndex() == 0

            # Auto-strip leading '/' on WelcomeView textEdited so '//help' never appears
            window.welcome_view._on_cmd_text_edited("/help")

            # Typing 'help' on WelcomeView opens CommandListPopup
            window.welcome_view.cmd_input.setText("help")
            window.welcome_view.cmd_input.returnPressed.emit()
            qt_app.processEvents()
            assert window.command_popup.isHidden() is False
            window.command_popup.hide()

            # /list & /status away from WelcomeView
            bob = PeerInfo(name="Bob", ip="127.0.0.1", tcp_port=5002, status="online")
            window.sig_peer_updated.emit(bob)
            qt_app.processEvents()

            window.welcome_view.cmd_input.setText("list")
            window.welcome_view.cmd_input.returnPressed.emit()
            qt_app.processEvents()
            assert "[/list] 1 peer:" in window.log_drawer.log_view.toPlainText()

            window.welcome_view.cmd_input.setText("status away")
            window.welcome_view.cmd_input.returnPressed.emit()
            qt_app.processEvents()
            assert window.combo_status.currentText() == "Away"
            assert "away" in status_changes

            # /chat bob opens chat canvas for Bob
            window.welcome_view.cmd_input.setText("chat bob")
            window.welcome_view.cmd_input.returnPressed.emit()
            qt_app.processEvents()
            assert window.chat_stack.currentIndex() == 1
            assert window.current_partner is not None and window.current_partner.name == "Bob"

            # 2. In active chat composer: /help opens popup & /xyz warns without sending TCP text
            window.composer.set_text("/help")
            window.on_click_send_message()
            qt_app.processEvents()
            assert window.command_popup.isHidden() is False
            window.command_popup.hide()

            window.composer.set_text("/xyz")
            window.on_click_send_message()
            qt_app.processEvents()
            assert sent_msgs == []
            assert any(t._title == "Lệnh không hợp lệ" for t in window.toast_manager._toasts)

            # /send <file_path> triggers send_file_callback
            sample = os.path.join({tmpdir!r}, "doc.txt")
            with open(sample, "w", encoding="utf-8") as f:
                f.write("data")
            window.composer.set_text(f'/send "{{sample}}"')
            window.on_click_send_message()
            qt_app.processEvents()
            assert sent_files == [("Bob", sample)]

            # /leave returns to WelcomeView
            window.composer.set_text("/leave")
            window.on_click_send_message()
            qt_app.processEvents()
            assert window.chat_stack.currentIndex() == 0
            assert window.current_partner is None

            # /quit closes window
            window.welcome_view.cmd_input.setText("quit")
            window.welcome_view.cmd_input.returnPressed.emit()
            qt_app.processEvents()
            assert window.isVisible() is False

            print("SLASH_COMMANDS_OK", flush=True)
            """
            res = _run_offscreen_python(child_script, timeout=15.0)

        self.assertEqual(res.returncode, 0, f"stdout={res.stdout!r}, stderr={res.stderr!r}")
        self.assertIn("SLASH_COMMANDS_OK", res.stdout)


if __name__ == "__main__":
    unittest.main()
