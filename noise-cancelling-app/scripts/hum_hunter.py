"""Walk around with the phone and find the hums the app could make quieter.

    python scripts/hum_hunter.py        # leave it running, scan the code, tap Start

It plays nothing and uses neither the Mac's microphone nor its speakers. The phone's sound travels only over the
local network; only the spots you save are written, to `home-recordings/`, which stays on the Mac.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.hunt.serve import serve  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.address import guess_local_ip  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default=None, help="this Mac's address on the local network, if guessed wrong")
    parser.add_argument("--port", type=int, default=8444)
    parser.add_argument("--folder", type=Path, default=APP_ROOT / "home-recordings", help="where spots are saved")
    args = parser.parse_args()
    ip = args.ip or guess_local_ip()
    if ip.startswith("127.") and not args.ip:
        raise SystemExit("this Mac has no network address: join the Wi-Fi the phone is on")
    _, address = serve(args.folder, ip, port=args.port)
    print(f"\nOn the phone, on the same Wi-Fi, open:\n\n    {address}\n")
    try:
        import segno

        segno.make(address, error="l").terminal(compact=True)
    except ImportError:
        print("For a code to scan instead: pip install segno\n")
    print("The phone warns once that the certificate is its own: choose Advanced, then continue.\n"
          f"Saved spots go to {args.folder}. Ctrl-C stops.")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
