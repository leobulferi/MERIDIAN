"""LAN IP detection for the diagnostics endpoint (iPhone-on-same-Wi-Fi access)."""

from __future__ import annotations

import socket


def get_lan_ip() -> str:
    """Best-effort LAN IP of this machine. Falls back to loopback if undetectable.

    Uses a UDP "connect" to a public address purely to make the OS pick the outbound
    interface; no packet is actually sent (UDP connect just binds a route), so this
    works even fully offline and requires no real network access.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return str(sock.getsockname()[0])
    except OSError:
        try:
            return str(socket.gethostbyname(socket.gethostname()))
        except OSError:
            return "127.0.0.1"
    finally:
        sock.close()
