"""Automated tests for protocol packing, parsing, framing, and fuzzing (13 TCs)."""

import os
import socket
import tempfile
import threading
import time
import unittest

from network.file_sender import FileSenderThread
from network.protocol import (
    TYPE_FILE_CHUNK,
    TYPE_FILE_END,
    TYPE_FILE_START,
    TYPE_MSG,
    pack_hello,
    pack_msg,
    parse_hello_packet,
    parse_tcp_header,
)
from network.tcp_receiver import MAX_HEADER_BYTES, TCPServer
from network.tcp_sender import TCPSender
from tests.helpers import get_free_tcp_port, start_tcp_server, wait_until


class TestProtocolAndFraming(unittest.TestCase):
    """Protocol & Framing tests covering TC-BRF-039..044 and TC-EDG-014..019, 051."""

    def test_tc_brf_039_pack_and_parse_hello(self) -> None:
        raw_on = pack_hello("Alice", 5001, "online")
        raw_away = pack_hello("Alice", 5001, "away")
        self.assertEqual(raw_on, b"HELLO|Alice|5001|online")
        self.assertEqual(raw_away, b"HELLO|Alice|5001|away")

        peer_on = parse_hello_packet(raw_on.decode("utf-8"), "192.168.1.10")
        self.assertIsNotNone(peer_on)
        self.assertEqual(peer_on.name, "Alice")
        self.assertEqual(peer_on.ip, "192.168.1.10")
        self.assertEqual(peer_on.tcp_port, 5001)
        self.assertEqual(peer_on.status, "online")

        peer_away = parse_hello_packet(raw_away.decode("utf-8"), "192.168.1.10")
        self.assertIsNotNone(peer_away)
        self.assertEqual(peer_away.status, "away")

    def test_tc_brf_040_msg_utf8_byte_length(self) -> None:
        packed_vi = pack_msg("Alice", "Á")
        self.assertTrue(packed_vi.startswith(b"MSG|Alice|2\n"))
        self.assertEqual(packed_vi.split(b"\n", 1)[1], "Á".encode("utf-8"))

        packed_emoji = pack_msg("Alice", "🚀")
        self.assertTrue(packed_emoji.startswith(b"MSG|Alice|4\n"))
        self.assertEqual(packed_emoji.split(b"\n", 1)[1], "🚀".encode("utf-8"))

        parsed = parse_tcp_header("MSG|Alice|4\n")
        self.assertEqual(parsed, {"type": TYPE_MSG, "sender": "Alice", "length": 4})

    def test_tc_brf_041_tcp_coalescing(self) -> None:
        received = []
        lock = threading.Lock()
        server, port = start_tcp_server(
            on_message_received=lambda s, t: (lock.acquire(), received.append((s, t)), lock.release())
        )
        try:
            coalesced = b"".join(pack_msg("Bob", f"msg-{i}") for i in range(10))
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                client.sendall(coalesced)
            ok = wait_until(lambda: len(received) == 10, timeout=3.0)
            self.assertTrue(ok, f"Expected 10 coalesced messages, got {len(received)}")
            self.assertEqual(received, [("Bob", f"msg-{i}") for i in range(10)])
        finally:
            server.stop()

    def test_tc_brf_042_tcp_fragmentation(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        try:
            frame = pack_msg("Bob", "Hello World!")
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                for i in range(len(frame)):
                    client.sendall(frame[i : i + 1])
                    time.sleep(0.002)
            ok = wait_until(lambda: len(received) == 1, timeout=3.0)
            self.assertTrue(ok, "Fragmented message was not assembled")
            self.assertEqual(received, [("Bob", "Hello World!")])
        finally:
            server.stop()

    def test_tc_brf_043_file_frame_sequence(self) -> None:
        captured_frames = []
        done_evt = threading.Event()
        port = get_free_tcp_port()

        def _mock_receiver() -> None:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("127.0.0.1", port))
                srv.listen(1)
                srv.settimeout(5.0)
                conn, _ = srv.accept()
                with conn:
                    while True:
                        line = TCPServer.recv_line(conn)
                        if line is None:
                            break
                        hdr = parse_tcp_header(line)
                        captured_frames.append(hdr)
                        if hdr and hdr["type"] == TYPE_FILE_CHUNK:
                            TCPServer.recv_exact(conn, hdr["length"])
                        elif hdr and hdr["type"] == TYPE_FILE_END:
                            break
            done_evt.set()

        srv_thread = threading.Thread(target=_mock_receiver, daemon=True)
        srv_thread.start()

        with tempfile.TemporaryDirectory() as tmpdir:
            fpath = os.path.join(tmpdir, "sample.bin")
            with open(fpath, "wb") as f:
                f.write(b"\xab" * 150_000)

            results = []
            sender = FileSenderThread(
                peer_ip="127.0.0.1",
                peer_port=port,
                sender_name="Alice",
                file_path=fpath,
                finished_callback=lambda fn, ok, msg: results.append((fn, ok, msg)),
            )
            sender.start()
            sender.join(timeout=5.0)
            self.assertTrue(done_evt.wait(timeout=5.0))

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0][1], f"FileSenderThread failed: {results[0]}")
        self.assertEqual(len(captured_frames), 5)
        self.assertEqual(captured_frames[0]["type"], TYPE_FILE_START)
        self.assertEqual(captured_frames[0]["file_size"], 150_000)
        self.assertEqual(
            [f["length"] for f in captured_frames[1:4]],
            [65536, 65536, 18928],
        )
        self.assertEqual(captured_frames[4]["type"], TYPE_FILE_END)
        self.assertEqual(captured_frames[4]["filename"], "sample.bin")

    def test_tc_brf_044_bye_on_close_all(self) -> None:
        disconnected = []
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t)),
            on_peer_disconnected=lambda s: disconnected.append(s),
        )
        sender = TCPSender()
        try:
            sock = sender.connect_to_peer("127.0.0.1", port)
            self.assertIsNotNone(sock)
            self.assertTrue(sender.send_chat_message(sock, "Alice", "hi"))
            self.assertTrue(wait_until(lambda: len(received) == 1, timeout=2.0))

            sender.close_all("Alice")
            ok = wait_until(lambda: "Alice" in disconnected, timeout=2.0)
            self.assertTrue(ok, f"Expected on_peer_disconnected('Alice'), got {disconnected}")
        finally:
            sender.close_all(None)
            server.stop()

    def test_tc_edg_014_blank_lines_between_frames(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        try:
            payload = b"\n\r\n\nMSG|Bob|2\nhi\n\nMSG|Bob|3\nbye\n"
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                client.sendall(payload)
            ok = wait_until(lambda: len(received) == 2, timeout=3.0)
            self.assertTrue(ok, f"Expected 2 messages despite blank lines, got {received}")
            self.assertEqual(received, [("Bob", "hi"), ("Bob", "bye")])
        finally:
            server.stop()

    def test_tc_edg_015_malformed_tcp_headers(self) -> None:
        for bad in ("UNKNOWN|1|2\n", "MSG|Bob|-5\n", "MSG|Bob|abc\n", "MSG|   |2\n", "BYE|   \n"):
            self.assertIsNone(parse_tcp_header(bad), f"Header should be rejected: {bad!r}")

        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        try:
            stream = (
                b"UNKNOWN|1|2\n"
                b"MSG|Bob|-5\n"
                b"MSG|Bob|abc\n"
                b"MSG|   |0\n"
                b"MSG|Bob|2\nok"
            )
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                client.sendall(stream)
            ok = wait_until(lambda: received == [("Bob", "ok")], timeout=3.0)
            self.assertTrue(ok, f"Expected valid frame after malformed headers, got {received}")
        finally:
            server.stop()

    def test_tc_edg_016_oversized_header_rejected(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        try:
            oversized = b"MSG|Bob|" + (b"A" * (MAX_HEADER_BYTES + 500))
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as attacker:
                try:
                    attacker.sendall(oversized)
                except OSError:
                    pass
                attacker.settimeout(1.5)
                closed = False
                try:
                    if attacker.recv(1024) == b"":
                        closed = True
                except (ConnectionResetError, ConnectionAbortedError, OSError):
                    closed = True
                self.assertTrue(closed, "Server should close connection on oversized header")

            # Server must still accept normal connections afterward
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                client.sendall(pack_msg("Bob", "alive"))
            self.assertTrue(wait_until(lambda: ("Bob", "alive") in received, timeout=2.0))
        finally:
            server.stop()

    def test_tc_edg_017_huge_msg_length_dos(self) -> None:
        """BUG-08: Server/parser should reject absurdly large MSG length (e.g., 2GB)."""
        server, port = start_tcp_server()
        client = socket.create_connection(("127.0.0.1", port), timeout=2.0)
        try:
            client.sendall(b"MSG|Mallory|2000000000\nhello")
            client.settimeout(0.5)
            server_rejected = False
            try:
                data = client.recv(64)
                if data == b"":
                    server_rejected = True
            except socket.timeout:
                server_rejected = False
            except OSError:
                server_rejected = True

            self.assertTrue(
                server_rejected,
                "BUG-08 confirmed: TCPServer accepted MSG|Mallory|2000000000 without MAX_MSG_BYTES guard",
            )
        finally:
            try:
                client.close()
            except OSError:
                pass
            server.stop()

    def test_tc_edg_018_huge_file_chunk_length_dos(self) -> None:
        """BUG-08: Server/parser should reject absurdly large FILE_CHUNK length (e.g., 2GB)."""
        server, port = start_tcp_server()
        client = socket.create_connection(("127.0.0.1", port), timeout=2.0)
        try:
            client.sendall(b"FILE_START|Mallory|a.bin|100\nFILE_CHUNK|2000000000\n")
            client.settimeout(0.5)
            server_rejected = False
            try:
                data = client.recv(64)
                if data == b"":
                    server_rejected = True
            except socket.timeout:
                server_rejected = False
            except OSError:
                server_rejected = True

            self.assertTrue(
                server_rejected,
                "BUG-08 confirmed: TCPServer accepted FILE_CHUNK|2000000000 without MAX_CHUNK_BYTES guard",
            )
        finally:
            try:
                client.close()
            except OSError:
                pass
            server.stop()

    def test_tc_edg_019_zero_len_and_invalid_utf8_payload(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as client:
                client.sendall(b"MSG|Bob|0\n")
                client.sendall(b"MSG|Bob|4\n\xff\xfe\xfd\x80")
            ok = wait_until(lambda: len(received) == 2, timeout=3.0)
            self.assertTrue(ok, f"Expected 2 frames handled safely, got {received}")
            self.assertEqual(received[0], ("Bob", ""))
            self.assertEqual(received[1], ("Bob", "\ufffd\ufffd\ufffd\ufffd"))
        finally:
            server.stop()

    def test_tc_edg_051_delimiter_and_mixed_newlines_in_payload(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        sender = TCPSender()
        try:
            tricky = "a|b|c||MSG|Fake|5\nhello 'test' \"quote\"\r\nline2"
            sock = sender.connect_to_peer("127.0.0.1", port)
            self.assertIsNotNone(sock)
            self.assertTrue(sender.send_chat_message(sock, "Bob", tricky))
            ok = wait_until(lambda: len(received) == 1, timeout=3.0)
            self.assertTrue(ok)
            self.assertEqual(received[0], ("Bob", tricky))
        finally:
            sender.close_all(None)
            server.stop()


if __name__ == "__main__":
    unittest.main()
