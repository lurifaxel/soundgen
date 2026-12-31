"""The phone server with a second, encrypted door for a phone's browser. Start at `serve`.

The Mac's own programs use it as always, on 127.0.0.1. The phone opens a secret address over the local
network. Browsers give a page the microphone only over HTTPS, so the Mac makes its own certificate,
which the phone warns about once. Only holders of the address get in, and only to what the page needs.
"""

from __future__ import annotations

import secrets
import shutil
import ssl
import subprocess
import threading
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState

PAGE = Path(__file__).parent
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/bank.js": ("bank.js", "text/javascript"), "/link.js": ("link.js", "text/javascript"),
         "/mic-worklet.js": ("mic-worklet.js", "text/javascript")}
READS = {"/api/state", "/api/state-stream"}
WRITES = {"/api/stream", "/api/tone-bank", "/api/phone-heartbeat", "/api/phone-raw-audio"}
COOKIE = "phone_key"


class PageHandler(PhoneNoiseLabHandler):
    """The phone's side: the page, and the few calls it makes, for holders of the key."""

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        given = parse_qs(url.query).get("k", [""])[0]
        if url.path == "/" and self._matches(given):
            self._send_file("/", cookie=True)
        elif not self._known():
            self._refuse()
        elif url.path in FILES:
            self._send_file(url.path)
        elif url.path in READS:
            super().do_GET()
        else:
            self._refuse()

    def do_POST(self) -> None:  # noqa: N802
        if self._known() and urlparse(self.path).path in WRITES:
            super().do_POST()
        else:
            self.close_connection = True  # its body is left unread
            self._refuse()

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass  # ten readings a second, and the first address holds the key

    def _matches(self, key: str) -> bool:
        return secrets.compare_digest(key.encode(), self.server.key.encode())

    def _known(self) -> bool:
        cookies = dict(part.strip().partition("=")[::2] for part in self.headers.get("Cookie", "").split(";"))
        return self._matches(cookies.get(COOKIE, ""))

    def _refuse(self) -> None:
        self.send_error(HTTPStatus.FORBIDDEN, "open the address the Mac shows")

    def _send_file(self, path: str, *, cookie: bool = False) -> None:
        name, kind = FILES[path]
        data = (PAGE / name).read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"{COOKIE}={self.server.key}; Path=/; Secure; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)


class PageServer(PhoneNoiseLabServer):
    """Shares everything with the plain server: the commands, the folder and the latest reading."""

    def __init__(self, address, plain: PhoneNoiseLabServer, key: str, certificate: tuple[Path, Path]) -> None:
        self.plain, self.key = plain, key
        super().__init__(address, PageHandler, plain.state)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*certificate)
        # The handshake waits for the first read, in the request's own thread: a slow phone holds up no other.
        self.socket = context.wrap_socket(self.socket, server_side=True, do_handshake_on_connect=False)

    @property
    def tone_bank(self):
        return self.plain.tone_bank

    @tone_bank.setter
    def tone_bank(self, reading) -> None:
        self.plain.tone_bank = reading

    def handle_error(self, request, client_address) -> None:
        pass  # a phone that turns the certificate down, or leaves


def make_certificate(folder: Path, ip: str) -> tuple[Path, Path]:
    """A certificate for this Mac's address, kept so that the phone only has to accept it once."""
    folder.mkdir(parents=True, exist_ok=True)
    certificate, key = folder / f"{ip}.crt", folder / f"{ip}.key"
    if certificate.exists() and key.exists():
        return certificate, key
    if not shutil.which("openssl"):
        raise RuntimeError("openssl is needed to make the certificate")
    settings = folder / f"{ip}.cnf"
    settings.write_text(f"[req]\ndistinguished_name=name\nprompt=no\nx509_extensions=use\n[name]\nCN={ip}\n"
                        f"[use]\nsubjectAltName=IP:{ip}\nbasicConstraints=CA:FALSE\n"
                        "extendedKeyUsage=serverAuth\nkeyUsage=digitalSignature,keyEncipherment\n")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "397",
                    "-config", str(settings), "-keyout", str(key), "-out", str(certificate)],
                   check=True, capture_output=True)
    key.chmod(0o600)
    return certificate, key


def serve(run_dir: Path, ip: str, *, port: int = 8765, page_port: int = 8443,
          key: str | None = None) -> tuple[PhoneNoiseLabServer, PageServer, str]:
    """Start both doors in the background. Returns them and the address for the phone."""
    run_dir.mkdir(parents=True, exist_ok=True)
    state = PhoneNoiseLabState(run_dir, f"http://127.0.0.1:{port}", 48000)
    plain = PhoneNoiseLabServer(("127.0.0.1", port), _Quiet, state)
    page = PageServer(("0.0.0.0", page_port), plain, key or secrets.token_urlsafe(9),
                      make_certificate(run_dir / "certificate", ip))
    for server in (plain, page):
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
    return plain, page, f"https://{ip}:{page.server_address[1]}/?k={page.key}"


class _Quiet(PhoneNoiseLabHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass
