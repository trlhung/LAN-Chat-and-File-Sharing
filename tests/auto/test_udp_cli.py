"""Automated tests for UDP discovery, reaper, and CLI argument handling (12 TCs)."""

import socket
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch

import app as app_module
from network.protocol import pack_hello, parse_hello_packet
from network.udp_receiver import ReaperThread, UDPListener
from network.udp_sender import UDPBroadcaster
from tests.helpers import get_free_udp_port, wait_until


class TestUDPDiscoveryAndCLI(unittest.TestCase):
    """UDP discovery, CLI validation, and thread lifecycle tests."""

    def test_tc_brf_002_udp_broadcast_interval_3s(self) -> None:
        port = get_free_udp_port()
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        recv_sock.bind(("127.0.0.1", port))
        recv_sock.settimeout(4.5)

        broadcaster = UDPBroadcaster(
            name="Alice",
            tcp_port=5001,
            status="online",
            udp_port=port,
            broadcast_ip="127.0.0.1",
        )
        timestamps = []
        payloads = []
        try:
            broadcaster.start()
            deadline = time.monotonic() + 7.2
            while len(timestamps) < 3 and time.monotonic() < deadline:
                data, _ = recv_sock.recvfrom(1024)
                timestamps.append(time.monotonic())
                payloads.append(data)
        finally:
            broadcaster.stop()
            broadcaster.join(timeout=2.0)
            recv_sock.close()

        self.assertGreaterEqual(len(timestamps), 3, f"Expected >=3 packets, got {len(timestamps)}")
        for pkt in payloads:
            self.assertEqual(pkt, b"HELLO|Alice|5001|online")
        dt1 = timestamps[1] - timestamps[0]
        dt2 = timestamps[2] - timestamps[1]
        self.assertTrue(2.4 <= dt1 <= 3.6, f"Unexpected interval 1: {dt1:.2f}s")
        self.assertTrue(2.4 <= dt2 <= 3.6, f"Unexpected interval 2: {dt2:.2f}s")

    def test_tc_brf_004_ignore_self_hello(self) -> None:
        port = get_free_udp_port()
        updated = []
        listener = UDPListener(
            my_name="Alice",
            udp_port=port,
            on_peer_updated=lambda p: updated.append(p.name),
        )
        broadcaster = UDPBroadcaster(
            name="Alice",
            tcp_port=5001,
            udp_port=port,
            broadcast_ip="127.0.0.1",
        )
        try:
            listener.start()
            self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))
            broadcaster.start()

            # Send a control HELLO from Bob to confirm listener is actively receiving
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(b"HELLO|Bob|5002|online", ("127.0.0.1", port))
            self.assertTrue(wait_until(lambda: "Bob" in listener.peers, timeout=2.0))
            time.sleep(0.5)

            self.assertNotIn("Alice", listener.peers)
            self.assertNotIn("Alice", updated)
        finally:
            broadcaster.stop()
            broadcaster.join(timeout=2.0)
            listener.stop()

    def test_tc_brf_006_peer_timeout_10s_reaper(self) -> None:
        port = get_free_udp_port()
        offlined = []
        listener = UDPListener(
            my_name="Alice",
            udp_port=port,
            on_peer_offline=lambda name: offlined.append(name),
        )
        try:
            listener.start()
            self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))

            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(b"HELLO|Bob|5002|online", ("127.0.0.1", port))
            self.assertTrue(wait_until(lambda: "Bob" in listener.peers, timeout=2.0))

            # At 9.5s elapsed: still alive
            with listener.lock:
                listener.peers["Bob"].last_seen = time.time() - 9.5
            listener.reaper_check()
            self.assertIn("Bob", listener.peers)
            self.assertEqual(offlined, [])

            # At 10.5s elapsed: real ReaperThread should remove Bob within ~1.5s
            with listener.lock:
                listener.peers["Bob"].last_seen = time.time() - 10.5
            removed = wait_until(lambda: "Bob" in offlined, timeout=2.5)
            self.assertTrue(removed, "Peer was not reaped after >10s timeout")
            self.assertNotIn("Bob", listener.peers)
        finally:
            listener.stop()

    def test_tc_brf_014_away_status_persists_across_heartbeats(self) -> None:
        port = get_free_udp_port()
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        recv_sock.bind(("127.0.0.1", port))
        recv_sock.settimeout(4.5)

        broadcaster = UDPBroadcaster(
            name="Alice",
            tcp_port=5001,
            status="online",
            udp_port=port,
            broadcast_ip="127.0.0.1",
        )
        payloads = []
        try:
            broadcaster.start()
            self.assertTrue(wait_until(lambda: broadcaster._sock is not None, timeout=2.0))
            # Consume initial online packet if already sent
            recv_sock.settimeout(0.3)
            try:
                recv_sock.recvfrom(1024)
            except socket.timeout:
                pass
            recv_sock.settimeout(4.5)

            broadcaster.set_status("away")
            deadline = time.monotonic() + 7.0
            while len(payloads) < 3 and time.monotonic() < deadline:
                data, _ = recv_sock.recvfrom(1024)
                payloads.append(data)
        finally:
            broadcaster.stop()
            broadcaster.join(timeout=2.0)
            recv_sock.close()

        self.assertGreaterEqual(len(payloads), 3)
        for pkt in payloads:
            self.assertEqual(pkt, b"HELLO|Alice|5001|away")

    def test_tc_edg_004_cli_port_zero(self) -> None:
        """Port 0 is rejected by parse_hello_packet, so CLI must reject --port 0."""
        self.assertIsNone(
            parse_hello_packet(pack_hello("Alice", 0, "online").decode("utf-8"), "127.0.0.1")
        )
        with patch.object(sys, "argv", ["app.py", "--name", "Alice", "--port", "0"]):
            with self.assertRaises(
                SystemExit,
                msg="CLI accepted --port 0 which causes invisible peer in parse_hello_packet",
            ):
                app_module.parse_arguments()

    def test_tc_edg_005_cli_port_out_of_range(self) -> None:
        """CLI must reject non-numeric, negative, and >65535 ports."""
        proc = subprocess.run(
            [sys.executable, "app.py", "--name", "Alice", "--port", "abc"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertNotEqual(proc.returncode, 0)

        for bad_port in ("-1", "65536"):
            with patch.object(sys, "argv", ["app.py", "--name", "Alice", "--port", bad_port]):
                with self.assertRaises(
                    SystemExit,
                    msg=f"CLI accepted invalid out-of-range --port {bad_port}",
                ):
                    app_module.parse_arguments()

    def test_tc_edg_006_cli_empty_or_whitespace_name(self) -> None:
        """Empty/whitespace --name produces invisible peers and must be rejected or defaulted."""
        self.assertIsNone(parse_hello_packet("HELLO||5001|online", "127.0.0.1"))
        self.assertIsNone(parse_hello_packet("HELLO|   |5001|online", "127.0.0.1"))

        for bad_name in ("", "   "):
            with patch.object(sys, "argv", ["app.py", "--name", bad_name, "--port", "5001"]):
                try:
                    args = app_module.parse_arguments()
                except SystemExit:
                    continue
                self.assertTrue(
                    bool(args.name.strip()),
                    f"CLI accepted empty/whitespace --name {bad_name!r}",
                )

    def test_tc_edg_007_name_with_pipe_or_spaces_self_discovery(self) -> None:
        """BUG-05: Name containing '|' or leading/trailing spaces must not self-discover."""
        for raw_name in ("A|B", " Alice "):
            port = get_free_udp_port()
            listener = UDPListener(my_name=raw_name, udp_port=port)
            broadcaster = UDPBroadcaster(
                name=raw_name,
                tcp_port=5001,
                udp_port=port,
                broadcast_ip="127.0.0.1",
            )
            try:
                listener.start()
                self.assertTrue(wait_until(lambda: listener.sock is not None, timeout=2.0))
                broadcaster.start()
                time.sleep(0.6)
                self.assertEqual(
                    listener.peers,
                    {},
                    f"BUG-05 confirmed: app self-discovered with --name {raw_name!r}: {listener.peers}",
                )
            finally:
                broadcaster.stop()
                broadcaster.join(timeout=2.0)
                listener.stop()

    def test_tc_edg_008_duplicate_peer_names(self) -> None:
        """BUG-05 / BUG-15: Duplicate names on different endpoints must not collide/drop."""
        port = get_free_udp_port()
        listener = UDPListener(my_name="Alice", udp_port=port)
        try:
            listener.start()
            self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))

            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(b"HELLO|Bob|5001|online", ("127.0.0.1", port))
                s.sendto(b"HELLO|Bob|5002|online", ("127.0.0.1", port))

            time.sleep(0.3)
            with listener.lock:
                ports = {p.tcp_port for p in listener.peers.values()}
            self.assertEqual(
                ports,
                {5001, 5002},
                f"BUG-05/15 confirmed: duplicate name 'Bob' overwrote endpoint, kept only {ports}",
            )
        finally:
            listener.stop()

    def test_tc_edg_012_malformed_udp_fuzzing(self) -> None:
        port = get_free_udp_port()
        listener = UDPListener(my_name="Alice", udp_port=port)
        try:
            listener.start()
            self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))

            garbage_packets = [
                b"",
                b"PING|Bob|5002|online",
                b"HELLO|Bob|5002",
                b"HELLO|Bob|notaport|online",
                b"HELLO|Bob|0|online",
                b"HELLO|Bob|65536|online",
                b"\xff\xfe\xfd\x80",
                b"HELLO|Bob|5002|online|extra",
            ]
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                for pkt in garbage_packets:
                    s.sendto(pkt, ("127.0.0.1", port))
                s.sendto(b"HELLO|ValidPeer|5005|online", ("127.0.0.1", port))

            ok = wait_until(lambda: "ValidPeer" in listener.peers, timeout=2.0)
            self.assertTrue(ok, "UDPListener stopped handling valid packets after fuzzing")
            self.assertTrue(listener.is_alive())
            self.assertEqual(list(listener.peers.keys()), ["ValidPeer"])
        finally:
            listener.stop()

    def test_tc_edg_031_status_toggle_race_with_stop(self) -> None:
        errors = []
        for _ in range(5):
            port = get_free_udp_port()
            broadcaster = UDPBroadcaster(
                name="Alice",
                tcp_port=5001,
                udp_port=port,
                broadcast_ip="127.0.0.1",
            )
            broadcaster.start()
            self.assertTrue(wait_until(lambda: broadcaster._sock is not None, timeout=2.0))

            def _toggle() -> None:
                try:
                    for i in range(500):
                        broadcaster.set_status("away" if i % 2 == 0 else "online")
                except Exception as exc:
                    errors.append(exc)

            t = threading.Thread(target=_toggle, daemon=True)
            t.start()
            time.sleep(0.005)
            broadcaster.stop()
            t.join(timeout=2.0)
            broadcaster.join(timeout=2.0)

        self.assertEqual(errors, [], f"Uncaught exception during status/stop race: {errors}")

    def test_tc_edg_035_clean_shutdown_and_reaper_resilience(self) -> None:
        """BUG-16: ReaperThread should stop promptly and survive callback exceptions."""
        # Part A: exception resilience in ReaperThread
        calls = 0

        def _flaky_cb() -> None:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("transient error")

        reaper = ReaperThread(_flaky_cb, interval=0.05)
        reaper.start()
        time.sleep(0.25)
        alive_after_exc = reaper.is_alive()
        reaper.stop()
        reaper.join(timeout=1.0)
        self.assertTrue(
            alive_after_exc and calls >= 2,
            f"BUG-16 confirmed: ReaperThread died on first callback exception (calls={calls}, alive={alive_after_exc})",
        )

        # Part B: prompt stop on UDPListener
        port = get_free_udp_port()
        listener = UDPListener(my_name="Alice", udp_port=port)
        listener.start()
        self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))
        t0 = time.monotonic()
        listener.stop()
        elapsed = time.monotonic() - t0
        self.assertFalse(listener.is_alive())
        self.assertFalse(
            listener.reaperThread.is_alive(),
            "BUG-16 confirmed: ReaperThread still sleeping after UDPListener.stop()",
        )
        self.assertLess(elapsed, 0.5)


if __name__ == "__main__":
    unittest.main()
