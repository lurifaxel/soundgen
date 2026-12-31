"""The Mac's end of the hosted page: a direct WebRTC connection to the phone. Start at `serve_hosted`.

A phone opens the hosted page from a public address, so it warns about no certificate. The page leaves an offer
in the site's pairing box; this module picks it up and leaves an answer. Both are sealed with a secret that only
the address the Mac shows holds. After that, sound and readings go straight over the local network into the same
server state that the Mac's own page writes to. No STUN or TURN server is used, and only local network
addresses are offered, so nothing is ever relayed.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import ipaddress
import json
import secrets
import threading
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from noise_cancelling.phone.server.app import PhoneNoiseLabServer

CHUNK = 16000
WAITING_SEC, CONNECTED_SEC = 1.0, 5.0  # how often the pairing box is asked for an offer
MOST_MESSAGE_BYTES = 40_000_000  # a long raw recording


def serve_hosted(plain: PhoneNoiseLabServer, site: str, secret_file: Path) -> tuple[HostedPhone, str]:
    """Start waiting for the phone in the background. Returns the peer and the address for the phone."""
    peer = HostedPhone(plain, site, _secret(secret_file))
    threading.Thread(target=lambda: asyncio.run(peer.run()), daemon=True).start()
    return peer, f"{peer.site}/#k={peer.secret}"


class HostedPhone:
    """One phone at a time: a new offer replaces the connection before it."""

    def __init__(self, plain: PhoneNoiseLabServer, site: str, secret: str) -> None:
        self.plain, self.site, self.secret = plain, site.rstrip("/"), secret
        key = base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4))
        self.room, self.seal = hashlib.sha256(key).hexdigest()[:32], AESGCM(key)
        self.peer: RTCPeerConnection | None = None
        self.link = None
        self.failing = False
        self.stopped = threading.Event()

    async def run(self) -> None:
        clock = asyncio.get_running_loop().time
        asked, sent_revision = 0.0, -1
        while not self.stopped.is_set():
            connected = self.peer is not None and self.peer.connectionState == "connected"
            if clock() - asked >= (CONNECTED_SEC if connected else WAITING_SEC):
                asked = clock()
                if await self._meet_phone():
                    sent_revision = -1  # a new connection is told the state from the start
            sent_revision = self._push_state(sent_revision)
            await asyncio.sleep(0.02)
        if self.peer:
            await self.peer.close()

    async def _meet_phone(self) -> bool:
        """Answer an offer if the phone has left one. True when it had."""
        try:
            offer = await asyncio.to_thread(self._take_offer)
            if offer:
                await self._answer(offer)
        except (OSError, ValueError, KeyError, InvalidTag) as problem:
            if not self.failing:  # said once, not every second
                print(f"pairing through {self.site} failed: {problem!r}", flush=True)
            self.failing = True
            return False
        self.failing = False
        return offer is not None

    def _box(self, side: str) -> str:
        return f"{self.site}/api/pair?room={self.room}&side={side}"

    def _take_offer(self) -> dict | None:
        with urllib.request.urlopen(self._box("offer"), timeout=10) as response:
            if response.status != 200:
                return None
            note = base64.b64decode(response.read())
        return json.loads(self.seal.decrypt(note[:12], note[12:], b"offer"))

    def _leave_answer(self, answer: dict) -> None:
        iv = secrets.token_bytes(12)
        note = base64.b64encode(iv + self.seal.encrypt(iv, json.dumps(answer).encode(), b"answer"))
        urllib.request.urlopen(urllib.request.Request(self._box("answer"), data=note), timeout=10).close()

    async def _answer(self, offer: dict) -> None:
        if self.peer:
            await self.peer.close()
        self.peer, self.link = RTCPeerConnection(RTCConfiguration(iceServers=[])), None
        self.peer.on("datachannel", self._take_channel)
        await self.peer.setRemoteDescription(RTCSessionDescription(local_only(offer["sdp"]), "offer"))
        await self.peer.setLocalDescription(await self.peer.createAnswer())
        sdp = local_only(self.peer.localDescription.sdp)
        await asyncio.to_thread(self._leave_answer, {"id": offer["id"], "sdp": sdp})

    def _take_channel(self, channel) -> None:
        if channel.label == "link":
            self.link = channel
        pieces = bytearray()

        @channel.on("message")
        def on_message(piece: bytes) -> None:
            pieces.extend(piece[1:])
            if len(pieces) > MOST_MESSAGE_BYTES:
                pieces.clear()
            elif piece[0]:
                path, _, body = bytes(pieces).partition(b"\n")
                pieces.clear()
                try:
                    self._take(path.decode(), body)
                except Exception as problem:  # one bad message must not end the connection
                    print(f"the phone's message was not understood: {problem!r}", flush=True)

    def _take(self, path: str, body: bytes) -> None:
        """The same writes as the Mac's own page server takes."""
        url, state = urlparse(path), self.plain.state
        if url.path == "/api/stream":
            query = {name: values[0] for name, values in parse_qs(url.query).items()}
            state.feed.put(query["clock"], float(query["rate"]), int(query["start"]), body)
        elif url.path == "/api/tone-bank":
            self.plain.tone_bank = json.loads(body)
        elif url.path == "/api/phone-heartbeat":
            state.update_phone_client_status(json.loads(body))
        elif url.path == "/api/phone-raw-audio":
            state.record_raw_audio_capture(json.loads(body))

    def _push_state(self, sent_revision: int) -> int:
        if not self.link or self.link.readyState != "open" or self.plain.state.revision == sent_revision:
            return sent_revision
        snapshot = self.plain.state.snapshot()
        wanted = {"revision": snapshot["revision"], "current_command": snapshot["current_command"]}
        message = b"snapshot\n" + json.dumps(wanted).encode()
        for at in range(0, len(message), CHUNK):
            self.link.send(bytes([at + CHUNK >= len(message)]) + message[at:at + CHUNK])
        return snapshot["revision"]


def local_only(sdp: str) -> str:
    """The description without any candidate that could lead outside the local network."""
    keep = [line for line in sdp.splitlines() if not line.startswith("a=candidate:") or _is_local(line.split()[4])]
    return "\r\n".join(keep) + "\r\n"


def _is_local(host: str) -> bool:
    if host.endswith(".local"):  # the name a browser gives instead of its local address
        return True
    address = ipaddress.ip_address(host.split("%")[0])
    return address.is_private or address.is_link_local


def _secret(saved: Path) -> str:
    """Kept, so that the phone's page still works after the Mac's program is started again."""
    if saved.exists():
        return saved.read_text().strip()
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.touch(mode=0o600)
    secret = secrets.token_urlsafe(32)
    saved.write_text(secret + "\n")
    return secret
