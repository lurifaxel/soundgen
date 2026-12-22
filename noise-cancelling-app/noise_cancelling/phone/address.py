"""The address the phone should use to reach this Mac."""

from __future__ import annotations

import socket


def guess_public_base_url(port: int, host: str | None = None) -> str:
    ip = host if host and host not in {"0.0.0.0", "::"} else guess_local_ip()
    return f"http://{ip}:{int(port)}"


def guess_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return str(sock.getsockname()[0])
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()
