"""Run the phone server: it hands commands to the phone and keeps what comes back."""

from __future__ import annotations

import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path

from noise_cancelling.phone.address import guess_public_base_url
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState


class PhoneNoiseLabServer(ThreadingHTTPServer):
    tone_bank: dict[str, object] | None = None  # the phone's latest cancellation reading

    def __init__(self, address: tuple[str, int], handler, state: PhoneNoiseLabState) -> None:
        super().__init__(address, handler)
        self.state = state


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    base_url = args.public_base_url or guess_public_base_url(args.port, args.host)
    state = PhoneNoiseLabState(run_dir, base_url, args.sample_rate)
    server = PhoneNoiseLabServer((args.host, args.port), PhoneNoiseLabHandler, state)
    print(f"phone noise lab server listening on {base_url}")
    print(f"artifacts: {run_dir}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run the local Mac phone-noise control server")
    p.add_argument("--run-dir", default="runs/phone_noise_lab")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--public-base-url", default=None,
                   help="base URL advertised to the phone app, e.g. http://192.168.1.42:8765")
    p.add_argument("--sample-rate", type=int, default=48000)
    return p.parse_args()
