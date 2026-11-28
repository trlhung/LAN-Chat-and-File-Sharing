"""Automated tests for TCP chat messaging, ordering, and multi-peer concurrency (7 TCs)."""

import socket
import threading
import time
import unittest

from core.models import PeerInfo
from network.protocol import pack_msg
from network.tcp_sender import TCPSender
from network.udp_receiver import UDPListener
from tests.helpers import get_free_udp_port, start_tcp_server, wait_until


class TestTCPChatAndConcurrency(unittest.TestCase):
    """TCP chat tests covering TC-BRF-018, 019, 021, 027 and TC-EDG-025, 030, 032."""

    def test_tc_brf_018_burst_50_messages_ordered(self) -> None:
        received = []
        server, port = start_tcp_server(
            on_message_received=lambda s, t: received.append((s, t))
        )
        sender = TCPSender()
        try:
            sock = sender.connect_to_peer("127.0.0.1", port)
            self.assertIsNotNone(sock)
            for i in range(1, 51):
                self.assertTrue(sender.send_chat_message(sock, "Alice", f"Msg {i}"))

            ok = wait_until(lambda: len(received) == 50, timeout=4.0)
            self.assertTrue(ok, f"Expected 50 messages, got {len(received)}")
            self.assertEqual(received, [("Alice", f"Msg {i}") for i in range(1, 51)])
        finally:
            sender.close_all(None)
            server.stop()

    def test_tc_brf_019_bidirectional_full_duplex(self) -> None:
        recv_a = []
        recv_b = []
        srv_a, port_a = start_tcp_server(on_message_received=lambda s, t: recv_a.append((s, t)))
        srv_b, port_b = start_tcp_server(on_message_received=lambda s, t: recv_b.append((s, t)))
        snd_a = TCPSender()
        snd_b = TCPSender()
        try:
            def _send_a() -> None:
                sock = snd_a.connect_to_peer("127.0.0.1", port_b)
                for i in range(50):
                    snd_a.send_chat_message(sock, "Alice", f"A-{i}")

            def _send_b() -> None:
                sock = snd_b.connect_to_peer("127.0.0.1", port_a)
                for i in range(50):
                    snd_b.send_chat_message(sock, "Bob", f"B-{i}")

            ta = threading.Thread(target=_send_a)
            tb = threading.Thread(target=_send_b)
            ta.start()
            tb.start()
            ta.join(timeout=5.0)
            tb.join(timeout=5.0)

            self.assertTrue(wait_until(lambda: len(recv_a) == 50 and len(recv_b) == 50, timeout=4.0))
            self.assertEqual(recv_b, [("Alice", f"A-{i}") for i in range(50)])
            self.assertEqual(recv_a, [("Bob", f"B-{i}") for i in range(50)])
        finally:
            snd_a.close_all(None)
            snd_b.close_all(None)
            srv_a.stop()
            srv_b.stop()

    def test_tc_brf_021_utf8_vietnamese_and_emoji(self) -> None:
        received = []
        server, port = start_tcp_server(on_message_received=lambda s, t: received.append((s, t)))
        sender = TCPSender()
        try:
            text = "Chào buổi sáng ☀️ Tiếng Việt có dấu: ăâđêôơư 🚀✅"
            sock = sender.connect_to_peer("127.0.0.1", port)
            self.assertTrue(sender.send_chat_message(sock, "Alice", text))
            self.assertTrue(wait_until(lambda: len(received) == 1, timeout=2.0))
            self.assertEqual(received[0], ("Alice", text))
        finally:
            sender.close_all(None)
            server.stop()

    def test_tc_brf_027_three_peers_concurrent_mesh(self) -> None:
        names = ("Alice", "Bob", "Charlie")
        inboxes = {n: [] for n in names}
        locks = {n: threading.Lock() for n in names}
        servers = {}
        ports = {}
        senders = {n: TCPSender() for n in names}

        def _make_cb(target: str):
            def _cb(s: str, t: str) -> None:
                with locks[target]:
                    inboxes[target].append((s, t))
            return _cb

        try:
            for n in names:
                srv, p = start_tcp_server(on_message_received=_make_cb(n))
                servers[n] = srv
                ports[n] = p

            threads = []
            for src in names:
                for dst in names:
                    if src == dst:
                        continue

                    def _worker(s_name=src, d_name=dst) -> None:
                        sock = senders[s_name].connect_to_peer("127.0.0.1", ports[d_name])
                        for i in range(30):
                            senders[s_name].send_chat_message(sock, s_name, f"{s_name}->{d_name}:{i}")

                    t = threading.Thread(target=_worker)
                    threads.append(t)
                    t.start()

            for t in threads:
                t.join(timeout=5.0)

            ok = wait_until(lambda: all(len(inboxes[n]) == 60 for n in names), timeout=4.0)
            self.assertTrue(ok, f"Mesh counts: {{k: len(v) for k, v in inboxes.items()}}")
        finally:
            for snd in senders.values():
                snd.close_all(None)
            for srv in servers.values():
                srv.stop()

    def test_tc_edg_025_disconnect_mid_header_or_payload(self) -> None:
        received = []
        server, port = start_tcp_server(on_message_received=lambda s, t: received.append((s, t)))
        try:
            # Cut mid-header
            with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c1:
                c1.sendall(b"MSG|Bob|10")
            # Cut mid-payload
            with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c2:
                c2.sendall(b"MSG|Bob|10\nabc")

            time.sleep(0.2)
            self.assertEqual(received, [])

            # Subsequent valid frame still succeeds
            with socket.create_connection(("127.0.0.1", port), timeout=2.0) as c3:
                c3.sendall(pack_msg("Bob", "ok"))
            self.assertTrue(wait_until(lambda: received == [("Bob", "ok")], timeout=2.0))
        finally:
            server.stop()

    def test_tc_edg_030_peer_changes_tcp_port_mid_session(self) -> None:
        recv1 = []
        recv2 = []
        srv1, port1 = start_tcp_server(on_message_received=lambda s, t: recv1.append((s, t)))
        srv2, port2 = start_tcp_server(on_message_received=lambda s, t: recv2.append((s, t)))
        udp_port = get_free_udp_port()
        sender = TCPSender()
        state_lock = threading.Lock()
        peer_endpoints = {}

        def _on_peer_updated(peer: PeerInfo) -> None:
            new_key = f"{peer.ip}:{peer.tcp_port}"
            with state_lock:
                old_key = peer_endpoints.get(peer.name)
                peer_endpoints[peer.name] = new_key
                if old_key and old_key != new_key:
                    sender.close_connection(old_key)

        listener = UDPListener(my_name="Alice", udp_port=udp_port, on_peer_updated=_on_peer_updated)
        try:
            listener.start()
            self.assertTrue(wait_until(lambda: listener.reaperThread is not None, timeout=2.0))

            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.sendto(f"HELLO|Bob|{port1}|online".encode(), ("127.0.0.1", udp_port))
            self.assertTrue(wait_until(lambda: "Bob" in listener.peers, timeout=2.0))

            sock1 = sender.connect_to_peer("127.0.0.1", port1)
            self.assertTrue(sender.send_chat_message(sock1, "Alice", "before"))
            self.assertTrue(wait_until(lambda: recv1 == [("Alice", "before")], timeout=2.0))

            # Bob restarts on port2; endpoint-aware discovery registers new port2 peer
            srv1.stop()
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.sendto(f"HELLO|Bob|{port2}|online".encode(), ("127.0.0.1", udp_port))
            self.assertTrue(
                wait_until(
                    lambda: any(p.tcp_port == port2 for p in listener.peers.values()),
                    timeout=2.0,
                )
            )
            sender.close_connection(f"127.0.0.1:{port1}")
            self.assertNotIn(f"127.0.0.1:{port1}", sender._connections)

            sock2 = sender.connect_to_peer("127.0.0.1", port2)
            self.assertTrue(sender.send_chat_message(sock2, "Alice", "after"))
            self.assertTrue(wait_until(lambda: recv2 == [("Alice", "after")], timeout=2.0))
        finally:
            sender.close_all(None)
            listener.stop()
            srv1.stop()
            srv2.stop()

    def test_tc_edg_032_stress_5_clients_500_messages(self) -> None:
        received = []
        lock = threading.Lock()
        server, port = start_tcp_server(
            on_message_received=lambda s, t: (lock.acquire(), received.append((s, t)), lock.release())
        )
        senders = [TCPSender() for _ in range(5)]
        try:
            def _burst(idx: int) -> None:
                snd = senders[idx]
                sock = snd.connect_to_peer("127.0.0.1", port)
                for j in range(100):
                    snd.send_chat_message(sock, f"Peer{idx}", f"m-{j}")

            threads = [threading.Thread(target=_burst, args=(i,)) for i in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=8.0)

            ok = wait_until(lambda: len(received) == 500, timeout=5.0)
            self.assertTrue(ok, f"Expected 500 messages, got {len(received)}")
        finally:
            for snd in senders:
                snd.close_all(None)
            server.stop()


if __name__ == "__main__":
    unittest.main()
