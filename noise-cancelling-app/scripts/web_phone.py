"""Use a phone's browser as the microphone, over Wi-Fi: no cable and nothing to install.

    python scripts/web_phone.py          # leave it running, scan the code, tap Start
    python scripts/first_run.py --no-camera --max-tones 1       # in another terminal
    python scripts/web_phone.py --hosted                        # the page on the web: no certificate warning

It takes the place of the phone server that `prepare_phone_testbed.py` starts, so it stops that one. One it has
already started is left running, and one from another copy of the code is left alone while a run uses it.
It makes no sound. Recordings stay on the Mac and travel only over the local network.
With --hosted the phone loads the page from that site and connects straight back here (`phone/web/hosted.py`,
`pip install -r requirements-hosted.txt`). The site only introduces the two.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.address import guess_local_ip  # noqa: E402
from noise_cancelling.phone.web.running import remember, take_over  # noqa: E402
from noise_cancelling.phone.web.serve import serve  # noqa: E402
from noise_cancelling.testbed.services import stop_processes_on_port  # noqa: E402


HOSTED_SITE = "https://soundgen-phone.vercel.app"  # deploys from main: phone/hosted/


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default=None, help="this Mac's address on the local network, if guessed wrong")
    parser.add_argument("--run-dir", type=Path, default=APP_ROOT / "runs" / "web_phone")
    parser.add_argument("--restart", action="store_true", help="stop a phone server that is already running")
    parser.add_argument("--port", type=int, default=8765, help="for the Mac's own programs")
    parser.add_argument("--page-port", type=int, default=8443, help="for the phone")
    parser.add_argument("--hosted", metavar="URL", nargs="?", const=HOSTED_SITE, default=None,
                        help=f"use the hosted phone page, {HOSTED_SITE} unless another is given")
    args = parser.parse_args()
    if said := take_over(args.run_dir, port=args.port, page_port=args.page_port, restart=args.restart):
        print(said)
        if "    http" in said:
            _show_code(said.split("    ")[1].strip())
        return
    ip = args.ip or guess_local_ip()
    if ip.startswith("127.") and not args.ip:
        raise SystemExit("this Mac has no network address: join the Wi-Fi the phone is on")
    stop_processes_on_port(args.port)
    plain, _, address = serve(args.run_dir, ip, port=args.port, page_port=args.page_port)
    if args.hosted:
        from noise_cancelling.phone.web.hosted import serve_hosted  # needs aiortc, which the rest does not
        _, address = serve_hosted(plain, args.hosted, args.run_dir / "hosted_secret.txt")
    remember(args.run_dir, address)
    print(f"\nOn the phone, on the same Wi-Fi, open:\n\n    {address}\n")
    _show_code(address)
    if not args.hosted:
        print("The phone warns once that the certificate is its own: choose Advanced, then continue.")
    print("If macOS asks whether Python may accept connections, allow it. Ctrl-C stops.\n")
    seen = ""
    try:
        while True:
            time.sleep(1.0)
            status = plain.state.read_phone_client_status()
            meter = status.get("mic_meter") or {}
            now = "the phone's microphone is on" if meter.get("is_streaming") else "waiting for the phone"
            if now != seen:
                seen = now
                print(now, flush=True)
    except KeyboardInterrupt:
        pass


def _show_code(address: str) -> None:
    try:
        import segno
    except ImportError:
        print("For a code to scan instead: pip install segno\n")
        return
    segno.make(address, error="l").terminal(compact=True)


if __name__ == "__main__":
    main()
