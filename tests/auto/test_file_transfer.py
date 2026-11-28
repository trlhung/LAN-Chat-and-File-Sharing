"""Automated tests for TCP file transfer, integrity, edge cases, and security (16 TCs)."""

import os
import posixpath
import shutil
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from network.file_sender import FileSenderThread
from network.protocol import pack_file_chunk, pack_file_end, pack_file_start
from network.tcp_receiver import TCPServer
from network.tcp_sender import TCPSender
from tests.helpers import sha256_file, start_tcp_server, temp_download_dir, wait_until


class TestFileTransferAndSecurity(unittest.TestCase):
    """File transfer tests covering TC-BRF-033..036, 047, 048 and TC-EDG-020..044."""

    def test_tc_brf_033_file_transfer_integrity_sha256(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, path: completed.append((fn, path))
            )
            try:
                samples = [
                    ("notes.txt", b"Hello LAN Chat\nLine 2 UTF-8: Tieng Viet\n"),
                    ("image.png", b"\x89PNG\r\n\x1a\n" + os.urandom(120_000)),
                    ("archive.zip", b"PK\x03\x04" + os.urandom(250_000)),
                ]
                for fname, content in samples:
                    src_path = os.path.join(srcdir, fname)
                    with open(src_path, "wb") as f:
                        f.write(content)

                    done = []
                    t = FileSenderThread(
                        peer_ip="127.0.0.1",
                        peer_port=port,
                        sender_name="Alice",
                        file_path=src_path,
                        finished_callback=lambda fn, ok, msg, d=done: d.append((fn, ok, msg)),
                    )
                    t.start()
                    t.join(timeout=5.0)
                    self.assertTrue(wait_until(lambda n=len(samples): len(completed) >= 1, timeout=3.0))
                    self.assertEqual(done[0][1], True, f"Transfer failed: {done}")

                    saved_path = os.path.join(dldir, fname)
                    self.assertTrue(os.path.isfile(saved_path))
                    self.assertEqual(sha256_file(src_path), sha256_file(saved_path))
            finally:
                server.stop()

    def test_tc_brf_034_large_file_50mb_concurrent_with_chat(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            messages = []
            completed = []
            server, port = start_tcp_server(
                on_message_received=lambda s, t: messages.append((s, t)),
                on_file_completed=lambda fn, p: completed.append((fn, p)),
            )
            sender = TCPSender()
            try:
                src_path = os.path.join(srcdir, "big_50mb.bin")
                with open(src_path, "wb") as f:
                    f.write(b"\x5a\xa5\x12\x34" * (50 * 1024 * 1024 // 4))

                file_done = []
                ft = FileSenderThread(
                    peer_ip="127.0.0.1",
                    peer_port=port,
                    sender_name="Alice",
                    file_path=src_path,
                    finished_callback=lambda fn, ok, msg: file_done.append((fn, ok, msg)),
                )
                ft.start()

                sock = sender.connect_to_peer("127.0.0.1", port)
                for i in range(30):
                    self.assertTrue(sender.send_chat_message(sock, "Alice", f"chat-{i}"))

                chat_ok = wait_until(lambda: len(messages) == 30, timeout=5.0)
                self.assertTrue(chat_ok, f"Chat blocked/dropped during file transfer: {len(messages)}/30")

                ft.join(timeout=15.0)
                self.assertTrue(wait_until(lambda: len(completed) == 1, timeout=5.0))
                self.assertTrue(file_done and file_done[0][1])
                self.assertEqual(sha256_file(src_path), sha256_file(completed[0][1]))
            finally:
                sender.close_all(None)
                server.stop()

    def test_tc_brf_035_file_socket_close_no_false_disconnect(self) -> None:
        with temp_download_dir(), tempfile.TemporaryDirectory() as srcdir:
            disconnected = []
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p)),
                on_peer_disconnected=lambda s: disconnected.append(s),
            )
            try:
                src_path = os.path.join(srcdir, "doc.txt")
                with open(src_path, "wb") as f:
                    f.write(b"hello")
                t = FileSenderThread("127.0.0.1", port, "Alice", src_path)
                t.start()
                t.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: len(completed) == 1, timeout=2.0))
                time.sleep(0.25)
                self.assertEqual(disconnected, [])
            finally:
                server.stop()

    def test_tc_brf_036_duplicate_filename_no_overwrite(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            existing = os.path.join(dldir, "tailieu.pdf")
            with open(existing, "wb") as f:
                f.write(b"v0-original")

            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                for payload in (b"v1-second", b"v2-third"):
                    src_path = os.path.join(srcdir, "tailieu.pdf")
                    with open(src_path, "wb") as f:
                        f.write(payload)
                    t = FileSenderThread("127.0.0.1", port, "Alice", src_path)
                    t.start()
                    t.join(timeout=3.0)

                self.assertTrue(wait_until(lambda: len(completed) == 2, timeout=3.0))
                with open(os.path.join(dldir, "tailieu.pdf"), "rb") as f:
                    self.assertEqual(f.read(), b"v0-original")
                with open(os.path.join(dldir, "tailieu (1).pdf"), "rb") as f:
                    self.assertEqual(f.read(), b"v1-second")
                with open(os.path.join(dldir, "tailieu (2).pdf"), "rb") as f:
                    self.assertEqual(f.read(), b"v2-third")
            finally:
                server.stop()

    def test_tc_brf_047_interrupted_transfer_deletes_partial_file(self) -> None:
        with temp_download_dir() as dldir:
            failed = []
            server, port = start_tcp_server(
                on_file_failed=lambda fn, reason: failed.append((fn, reason))
            )
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                    client.sendall(pack_file_start("Bob", "cut.bin", 1_000_000))
                    client.sendall(pack_file_chunk(b"X" * 200_000))
                    # Close without FILE_END

                ok = wait_until(lambda: len(failed) == 1, timeout=3.0)
                self.assertTrue(ok, "Expected on_file_failed callback")
                self.assertEqual(failed[0][0], "cut.bin")
                self.assertTrue(
                    wait_until(lambda: not os.path.exists(os.path.join(dldir, "cut.bin")), timeout=2.0),
                    "Partial file was not deleted",
                )
            finally:
                server.stop()

    def test_tc_brf_048_non_existent_file_error(self) -> None:
        results = []
        t = FileSenderThread(
            peer_ip="127.0.0.1",
            peer_port=59999,
            sender_name="Alice",
            file_path="non_existent_file_123.bin",
            finished_callback=lambda fn, ok, msg: results.append((fn, ok, msg)),
        )
        t.start()
        t.join(timeout=3.0)
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0][1])

    def test_tc_edg_020_path_traversal_unix_and_windows(self) -> None:
        """BUG-08: Path traversal must strip both '/' and '\\' on every OS."""
        with temp_download_dir() as dldir:
            completed = []
            failed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p)),
                on_file_failed=lambda fn, r: failed.append((fn, r)),
            )
            try:
                # 1. Native check on current OS
                for raw_name in ("../../evil.txt", "..\\..\\evil2.exe"):
                    with socket.create_connection(("127.0.0.1", port), timeout=3.0) as c:
                        c.sendall(pack_file_start("Mallory", raw_name, 4))
                        c.sendall(pack_file_chunk(b"test"))
                        c.sendall(pack_file_end(raw_name))
                self.assertTrue(wait_until(lambda: len(completed) == 2, timeout=3.0))
                for _, saved in completed:
                    self.assertEqual(os.path.dirname(os.path.abspath(saved)), os.path.abspath(dldir))

                # 2. Simulate POSIX os.path.basename receiving Windows-style backslash traversal
                captured_names = []

                def _spy_open(directory: str, filename: str):
                    captured_names.append(filename)
                    raise PermissionError("spy stop before disk write")

                with (
                    patch("network.tcp_receiver.os.path.basename", side_effect=posixpath.basename),
                    patch.object(TCPServer, "_open_unique_file", side_effect=_spy_open),
                ):
                    with socket.create_connection(("127.0.0.1", port), timeout=3.0) as c:
                        c.sendall(b"FILE_START|Mallory|..\\..\\evil3.exe|4\n")
                        c.settimeout(2.0)
                        try:
                            c.recv(64)
                        except OSError:
                            pass

                self.assertEqual(len(captured_names), 1)
                self.assertNotIn(
                    "\\",
                    captured_names[0],
                    f"BUG-08 confirmed: backslash path traversal was not stripped on POSIX: {captured_names[0]!r}",
                )
            finally:
                server.stop()

    def test_tc_edg_021_dangerous_filenames_no_crash(self) -> None:
        with temp_download_dir() as dldir:
            completed = []
            failed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p)),
                on_file_failed=lambda fn, r: failed.append((fn, r)),
            )
            try:
                for bad_name in ("", "   ", ".", "..", "bad:file?.txt", "a*b<c>.txt"):
                    with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c:
                        c.sendall(f"FILE_START|Mallory|{bad_name}|4\n".encode("utf-8"))
                        c.sendall(pack_file_chunk(b"abcd"))
                        c.sendall(pack_file_end("bad"))

                with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c:
                    c.sendall(pack_file_start("Bob", "ok.txt", 2))
                    c.sendall(pack_file_chunk(b"ok"))
                    c.sendall(pack_file_end("ok.txt"))

                self.assertTrue(wait_until(lambda: any(fn == "ok.txt" for fn, _ in completed), timeout=3.0))
                self.assertTrue(os.path.isfile(os.path.join(dldir, "ok.txt")))
            finally:
                server.stop()

    def test_tc_edg_023_file_end_filename_mismatch(self) -> None:
        """BUG-08: FILE_END with mismatched filename should fail rather than complete."""
        with temp_download_dir():
            completed = []
            failed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p)),
                on_file_failed=lambda fn, r: failed.append((fn, r)),
            )
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=3.0) as c:
                    c.sendall(pack_file_start("Bob", "fileA.txt", 4))
                    c.sendall(pack_file_chunk(b"abcd"))
                    c.sendall(pack_file_end("fileB.txt"))

                wait_until(lambda: bool(completed or failed), timeout=2.0)
                self.assertTrue(
                    len(failed) == 1 and len(completed) == 0,
                    f"BUG-08 confirmed: mismatched FILE_END completed fileA.txt (completed={completed}, failed={failed})",
                )
            finally:
                server.stop()

    def test_tc_edg_024_orphan_chunk_and_exceeding_expected_size(self) -> None:
        """Orphan chunk ignored; chunks exceeding expected_size should stop early before writing excess."""
        with temp_download_dir():
            progress_events = []
            failed = []
            server, port = start_tcp_server(
                on_file_chunk_received=lambda fn, rcv, tot: progress_events.append((fn, rcv, tot)),
                on_file_failed=lambda fn, r: failed.append((fn, r)),
            )
            try:
                # 1. Orphan FILE_CHUNK without FILE_START
                with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c1:
                    c1.sendall(pack_file_chunk(b"hello"))
                time.sleep(0.15)
                self.assertEqual(progress_events, [])

                # 2. Exceeding expected_size (10 bytes declared, 1MB sent)
                with socket.create_connection(("127.0.0.1", port), timeout=3.0) as c2:
                    c2.sendall(pack_file_start("Bob", "over.bin", 10))
                    c2.sendall(pack_file_chunk(b"Z" * (1024 * 1024)))
                    c2.sendall(pack_file_end("over.bin"))

                self.assertTrue(wait_until(lambda: len(failed) == 1, timeout=3.0))
                max_written = max((rcv for _, rcv, _ in progress_events), default=0)
                self.assertLessEqual(
                    max_written,
                    10,
                    f"New issue confirmed: server wrote {max_written} bytes to disk even though expected_size=10",
                )
            finally:
                server.stop()

    def test_tc_edg_036_zero_byte_file(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            progress = []
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                src_path = os.path.join(srcdir, "empty.txt")
                with open(src_path, "wb"):
                    pass
                done = []
                t = FileSenderThread(
                    "127.0.0.1",
                    port,
                    "Alice",
                    src_path,
                    progress_callback=lambda fn, s, tot: progress.append((fn, s, tot)),
                    finished_callback=lambda fn, ok, msg: done.append((fn, ok, msg)),
                )
                t.start()
                t.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: len(completed) == 1, timeout=3.0))
                self.assertEqual(progress, [("empty.txt", 0, 0)])
                self.assertTrue(done[0][1])
                saved = os.path.join(dldir, "empty.txt")
                self.assertEqual(os.path.getsize(saved), 0)
            finally:
                server.stop()

    def test_tc_edg_037_chunk_boundary_sizes(self) -> None:
        with temp_download_dir(), tempfile.TemporaryDirectory() as srcdir:
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                for size in (65535, 65536, 65537):
                    src_path = os.path.join(srcdir, f"b_{size}.bin")
                    with open(src_path, "wb") as f:
                        f.write(os.urandom(size))
                    t = FileSenderThread("127.0.0.1", port, "Alice", src_path)
                    t.start()
                    t.join(timeout=4.0)

                self.assertTrue(wait_until(lambda: len(completed) == 3, timeout=4.0))
                for fn, saved in completed:
                    self.assertEqual(sha256_file(os.path.join(srcdir, fn)), sha256_file(saved))
                    self.assertEqual(os.path.getsize(saved), int(fn[2:-4]))
            finally:
                server.stop()

    def test_tc_edg_041_source_file_truncated_mid_transfer(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            failed = []
            server, port = start_tcp_server(
                on_file_failed=lambda fn, r: failed.append((fn, r))
            )
            try:
                src_path = os.path.join(srcdir, "dynamic.bin")
                with open(src_path, "wb") as f:
                    f.write(b"D" * (2 * 1024 * 1024))

                truncated = False

                def _on_progress(_fn: str, _sent: int, _total: int) -> None:
                    nonlocal truncated
                    if not truncated:
                        truncated = True
                        with open(src_path, "r+b") as fh:
                            fh.truncate(131072)

                done = []
                t = FileSenderThread(
                    "127.0.0.1",
                    port,
                    "Alice",
                    src_path,
                    progress_callback=_on_progress,
                    finished_callback=lambda fn, ok, msg: done.append((fn, ok, msg)),
                )
                t.start()
                t.join(timeout=5.0)
                self.assertTrue(wait_until(lambda: len(failed) == 1, timeout=3.0))
                self.assertIn("Incomplete file", failed[0][1])
                self.assertTrue(
                    wait_until(lambda: not os.path.exists(os.path.join(dldir, "dynamic.bin")), timeout=2.0),
                    "Partial file was not deleted after truncation",
                )
            finally:
                server.stop()

    def test_tc_edg_042_download_dir_deleted_or_readonly(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                # 1. Deleted downloads/ is recreated automatically
                shutil.rmtree(dldir)
                self.assertFalse(os.path.exists(dldir))
                f1 = os.path.join(srcdir, "recreate.txt")
                with open(f1, "wb") as f:
                    f.write(b"recreated")
                t1 = FileSenderThread("127.0.0.1", port, "Alice", f1)
                t1.start()
                t1.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: len(completed) == 1, timeout=3.0))
                self.assertTrue(os.path.isfile(os.path.join(dldir, "recreate.txt")))

                # 2. PermissionError during _open_unique_file does not crash TCPServer
                with patch.object(TCPServer, "_open_unique_file", side_effect=PermissionError("read-only")):
                    with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c:
                        c.settimeout(2.0)
                        try:
                            c.sendall(pack_file_start("Bob", "blocked.txt", 4))
                            c.sendall(pack_file_chunk(b"abcd"))
                            c.sendall(pack_file_end("blocked.txt"))
                            c.recv(64)
                        except OSError:
                            pass

                f2 = os.path.join(srcdir, "after_ro.txt")
                with open(f2, "wb") as f:
                    f.write(b"still works")
                t2 = FileSenderThread("127.0.0.1", port, "Alice", f2)
                t2.start()
                t2.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: len(completed) == 2, timeout=3.0))
            finally:
                server.stop()

    def test_tc_edg_043_special_chars_unicode_emoji_filename(self) -> None:
        with temp_download_dir() as dldir, tempfile.TemporaryDirectory() as srcdir:
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                # Real file with Vietnamese, spaces, (1), and emoji
                real_name = "Báo cáo bản (1) 🚀.txt"
                src_path = os.path.join(srcdir, real_name)
                with open(src_path, "wb") as f:
                    f.write(b"unicode-emoji")
                t = FileSenderThread("127.0.0.1", port, "Alice", src_path)
                t.start()
                t.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: len(completed) == 1, timeout=3.0))
                self.assertEqual(completed[0][0], real_name)

                # Raw pack_file_start with '|' sanitized to '_' and duplicate suffix
                for payload in (b"v1", b"v2"):
                    with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c:
                        c.sendall(pack_file_start("Alice", "Báo cáo | bản (1) 🚀.txt", len(payload)))
                        c.sendall(pack_file_chunk(payload))
                        c.sendall(pack_file_end("Báo cáo | bản (1) 🚀.txt"))
                self.assertTrue(wait_until(lambda: len(completed) == 3, timeout=3.0))
                self.assertTrue(os.path.isfile(os.path.join(dldir, "Báo cáo _ bản (1) 🚀.txt")))
                self.assertTrue(os.path.isfile(os.path.join(dldir, "Báo cáo _ bản (1) 🚀 (1).txt")))
            finally:
                server.stop()

    def test_tc_edg_044_max_path_long_filename(self) -> None:
        with temp_download_dir(), tempfile.TemporaryDirectory() as srcdir:
            completed = []
            server, port = start_tcp_server(
                on_file_completed=lambda fn, p: completed.append((fn, p))
            )
            try:
                long_name = ("a" * 245) + ".txt"
                with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c:
                    c.sendall(pack_file_start("Bob", long_name, 4))
                    c.sendall(pack_file_chunk(b"test"))
                    c.sendall(pack_file_end(long_name))
                time.sleep(0.15)

                normal = os.path.join(srcdir, "normal.txt")
                with open(normal, "wb") as f:
                    f.write(b"ok")
                t = FileSenderThread("127.0.0.1", port, "Alice", normal)
                t.start()
                t.join(timeout=3.0)
                self.assertTrue(wait_until(lambda: any(fn == "normal.txt" for fn, _ in completed), timeout=3.0))
                self.assertTrue(server.is_alive())
            finally:
                server.stop()


if __name__ == "__main__":
    unittest.main()
