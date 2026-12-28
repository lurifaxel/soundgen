"""Run one drift case using the existing ignored phone-comparison driver.

This tracked wrapper keeps the source selection reproducible. It imports
``runs/two_mac_glide.py`` for the established phone and remote-player behavior.
"""

from __future__ import annotations

import argparse
import signal
import sys
from datetime import UTC, datetime
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "runs"))

import two_mac_glide as driver  # noqa: E402


def main() -> None:
    """Run only the existing drifting source and save its report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("player")
    parser.add_argument("--source-volume", type=int, required=True)
    parser.add_argument("--local-volume", type=int, default=driver.DEFAULT_LOCAL_VOLUME)
    args = parser.parse_args()
    url = args.player.rstrip("/")
    if not driver.phone_page.phone_ready("http://127.0.0.1:8765"):
        raise SystemExit("The phone must already be streaming on port 8765")
    if driver.get(f"{url}/status").get("sounding"):
        raise SystemExit("The remote player is already sounding")
    if driver.GLIDE not in driver.get(f"{url}/sounds"):
        raise SystemExit("The remote player does not have the drift file")
    phone = driver.Phone("http://127.0.0.1:8765", driver.APP, driver.STEADY_MIC)
    folder = driver.APP / "runs" / "single-drift" / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    result = {"player": url, "source": driver.GLIDE, "command": sys.argv,
              "local_volume": args.local_volume, "cases": []}

    def timeout(_signum, _frame):
        raise TimeoutError("The drift case exceeded its time limit")

    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(120)
    try:
        result["room_floor"] = driver.capture(phone, folder, "room_floor")
        result["calibration"] = driver.calibrate(url)
        driver.home.ask(url, None, 0)
        volume = min(args.source_volume, result["calibration"]["volume"])
        if volume != args.source_volume:
            raise RuntimeError("requested source volume exceeds calibration")
        result["source_volume"] = volume
        print("Running glide", flush=True)
        case = driver.run_case(url, driver.GLIDE, volume, phone, folder / "glide",
                               result["room_floor"]["tone_dbfs"], args.local_volume)
        result["cases"].append(case)
        driver.save(folder / "summary.json", result)
    except BaseException as problem:
        result["error"] = str(problem) or type(problem).__name__
        raise
    finally:
        signal.alarm(0)
        try:
            driver.home.ask(url, None, 0)
        except OSError as problem:
            result["stop_error"] = str(problem)
        driver.save(folder / "summary.json", result)
        print(f"Saved {folder}", flush=True)


if __name__ == "__main__":
    main()
