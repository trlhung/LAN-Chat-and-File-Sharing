"""Shared utilities for the automated unittest suite."""

from contextlib import contextmanager
import hashlib
import os
import socket
import tempfile
import time
from typing import Callable, Iterator, Optional, Tuple

import config
from network.tcp_receiver import TCPServer


def get_free_tcp_port() -> int:
    """Return an unused localhost TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get_free_udp_port() -> int:
    """Return an unused localhost UDP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def sha256_file(path: str) -> str:
    """Compute SHA-256 hex digest of a file in 64KB blocks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def wait_until(predicate: Callable[[], bool], timeout: float = 3.0, interval: float = 0.02) -> bool:
    """Poll predicate until truthy or timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


@contextmanager
def temp_download_dir() -> Iterator[str]:
    """Temporarily redirect config.DOWNLOAD_DIR to an isolated temporary folder."""
    original = config.DOWNLOAD_DIR
    with tempfile.TemporaryDirectory() as tmpdir:
        config.DOWNLOAD_DIR = tmpdir
        try:
            yield tmpdir
        finally:
            config.DOWNLOAD_DIR = original


def start_tcp_server(
    on_message_received: Optional[Callable[[str, str], None]] = None,
    on_file_chunk_received: Optional[Callable[[str, int, int], None]] = None,
    on_file_completed: Optional[Callable[[str, str], None]] = None,
    on_peer_disconnected: Optional[Callable[[str], None]] = None,
    on_file_failed: Optional[Callable[[str, str], None]] = None,
    port: Optional[int] = None,
) -> Tuple[TCPServer, int]:
    """Start TCPServer bound on 127.0.0.1 and wait until listening."""
    tcp_port = port if port is not None else get_free_tcp_port()
    server = TCPServer(
        bind_ip="127.0.0.1",
        tcp_port=tcp_port,
        on_message_received=on_message_received,
        on_file_chunk_received=on_file_chunk_received,
        on_file_completed=on_file_completed,
        on_peer_disconnected=on_peer_disconnected,
        on_file_failed=on_file_failed,
    )
    server.start()

    def _ready() -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.2)
            return probe.connect_ex(("127.0.0.1", tcp_port)) == 0

    if not wait_until(_ready, timeout=3.0, interval=0.02):
        server.stop()
        raise RuntimeError(f"TCPServer failed to listen on 127.0.0.1:{tcp_port}")
    return server, tcp_port
