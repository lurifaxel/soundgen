"""The hum hunter's page for the phone, over HTTPS on the local network. Start at `serve`.

The secret address, the certificate and the check of who asks are the phone page's (`phone/web/serve.py`).
"""

from __future__ import annotations

import json
import secrets
import ssl
import sys
import threading
from http import HTTPStatus
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from noise_cancelling.hunt.spots import Hunt
from noise_cancelling.phone.web.serve import PAGE as PHONE_PAGE
from noise_cancelling.phone.web.serve import PageHandler, make_certificate

PAGE = Path(__file__).parent
FILES = {"/": (PAGE / "index.html", "text/html"), "/hunt.js": (PAGE / "hunt.js", "text/javascript"),
         "/mic-worklet.js": (PHONE_PAGE / "mic-worklet.js", "text/javascript")}
MOST_BYTES = 4_000_000  # about 20 s of sound


class HuntHandler(PageHandler):
    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if url.path == "/" and self._matches(parse_qs(url.query).get("k", [""])[0]):
            self._file("/", cookie=True)
        elif self._known() and url.path in FILES:
            self._file(url.path)
        else:
            self._refuse()

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        if not self._known() or url.path not in ("/audio", "/save", "/preview") or length > MOST_BYTES:
            self.close_connection = True  # its body is left unread
            self._refuse()
            return
        query = {name: values[0] for name, values in parse_qs(url.query).items()}
        body = self.rfile.read(length)
        if url.path == "/audio":
            block = np.frombuffer(body, dtype="<f4")
            shown = self.server.hunt.hear(query["clock"], int(query["rate"]), int(query["start"]), block)
        elif url.path == "/preview":
            shown = self.server.hunt.preview(json.loads(body)["spot"])  # outside the lock: listening goes on
        else:
            shown = self.server.hunt.save(json.loads(body)["name"])
        self._send_json(HTTPStatus.OK, shown)

    def _file(self, path: str, *, cookie: bool = False) -> None:
        source, kind = FILES[path]
        data = source.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"phone_key={self.server.key}; Path=/; Secure; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)


class HuntServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, hunt: Hunt, key: str, certificate: tuple[Path, Path]) -> None:
        self.hunt, self.key = hunt, key
        super().__init__(address, HuntHandler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*certificate)
        self.socket = context.wrap_socket(self.socket, server_side=True, do_handshake_on_connect=False)

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exc_info()[1], OSError):  # a phone that leaves is not worth a word
            super().handle_error(request, client_address)


def serve(folder: Path, ip: str, *, port: int = 8444) -> tuple[HuntServer, str]:
    """Start in the background. Returns the server and the address for the phone, the same from one day to the next."""
    folder.mkdir(parents=True, exist_ok=True)
    saved = folder / "key.txt"
    if not saved.exists():
        saved.touch(mode=0o600)
        saved.write_text(secrets.token_urlsafe(9))
    server = HuntServer(("0.0.0.0", port), Hunt(folder), saved.read_text().strip(),
                        make_certificate(folder / "certificate", ip))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"https://{ip}:{server.server_address[1]}/?k={server.key}"
