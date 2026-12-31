"""The hosted phone page in a real browser, end to end, with no phone and no Mac. Start at `main`.

    python tests/hosted_browser.py            # needs node with playwright, aiortc, and the hosted page's npm install
    python tests/hosted_browser.py https://soundgen-phone.vercel.app       # the same against the deployed site

Chromium, with a made-up microphone, opens the page from `hosted_site.mjs` and connects to the Mac's server. It
checks that the sound, readings, heartbeat and a raw recording arrive, that the server's commands reach the page,
that a reload reconnects, and then times one message from page to server against the Mac's own page.
"""

from __future__ import annotations

import math
import random
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from noise_cancelling.phone.web.hosted import serve_hosted  # noqa: E402
from noise_cancelling.phone.web.serve import serve  # noqa: E402

BUILD = ROOT / "noise_cancelling" / "phone" / "hosted" / "build.sh"


def made_up_room(path: Path) -> None:
    """A tone with a little noise, never exactly zero, which the page would read as lost sound."""
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, 48000, 0, "NONE", ""))
        out.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(2 * math.pi * 440 * n / 48000))
                                             + random.choice((-30, -10, 10, 30))) for n in range(480000)))


def timed(feed, found: dict[str, list[float]]) -> None:
    """Note how long each timed block took to get from the page into the server's feed."""
    put = feed.put

    def noting(clock: str, rate: float, start: int, body: bytes) -> None:
        if clock.startswith("bench-"):
            _, way, sent = clock.split("-")
            found.setdefault(way, []).append(time.time() * 1000 - float(sent))
        put(clock, rate, start, body)

    feed.put = noting


def main() -> None:
    deployed = sys.argv[1] if len(sys.argv) > 1 else None
    site = None
    if not deployed:
        subprocess.run(["bash", str(BUILD)], check=True)
        site = subprocess.Popen(["node", str(ROOT / "tests" / "hosted_site.mjs")], stdout=subprocess.PIPE, text=True)
    try:
        address = deployed or site.stdout.readline().strip()
        with tempfile.TemporaryDirectory() as folder:
            plain, page, local = serve(Path(folder), "127.0.0.1", port=0, page_port=0)
            peer, hosted = serve_hosted(plain, address, Path(folder) / "secret.txt")
            found: dict[str, list[float]] = {}
            timed(plain.state.feed, found)
            made_up_room(Path(folder) / "room.wav")
            run = ["node", str(ROOT / "tests" / "hosted_browser.cjs"), hosted, local,
                   f"http://127.0.0.1:{plain.server_address[1]}", str(Path(folder) / "room.wav")]
            code = subprocess.run(run, timeout=180).returncode
            for way, times in found.items():
                times.sort()
                print(f"{way}: page to server, {len(times)} blocks, median {times[len(times) // 2]:.1f} ms, "
                      f"19 in 20 within {times[int(len(times) * 0.95)]:.1f} ms, worst {times[-1]:.1f} ms")
            peer.stopped.set()
            page.shutdown()
            plain.shutdown()
    finally:
        if site:
            site.kill()
    sys.exit(code)


if __name__ == "__main__":
    main()
