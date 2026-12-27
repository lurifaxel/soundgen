#!/usr/bin/env python3
"""All the real tests in one short sitting, on the main Mac. Start at `main`.

    python scripts/real_tests.py

It says what to set up and waits for Enter. Then, one after the other:

1. delay: `delay_probe.py`, how short the Mac's delay from speaker to microphone can be made.
2. hum: `compare_following.py`, the same hum cancelled with and without `--continuous`.
3. JBL: `noise_cancelling.join_check`, only if the JBL is connected: could it join as a third speaker?

A step that fails does not stop the next. It ends with a few lines for each, also saved with everything that was
printed in `runs/real-tests/<time>/`. About 5 minutes, 8 if the hum comparison is close.
"""

from __future__ import annotations

import argparse
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = "http://127.0.0.1:8765"
JBL = "JBL Flip"
SETUP = """Set up on this Mac, the main one:
  Phone: propped where one of your ears would be, its cable in (or `web_phone.py` already running and open on it).
  Other Mac: play sounds/machine-hum-120Hz.wav, on repeat, as loud as a fridge or a bit louder. Leave it playing.
  JBL: optional. If you have it, connect it to this Mac over Bluetooth, knob at about half, near where you sit.
Then leave the desk alone and keep quiet. With the JBL you are asked once more, later, to stop the hum."""
MINUTES = {"setup": 3, "delay": 3, "hum": 12, "jbl": 4}  # after which a step is taken to hang


def step(command: list[str], minutes: float, log: Path) -> tuple[bool, str]:
    """Run one command, showing and keeping what it says. True if it ended well."""
    said: list[str] = []
    with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
        watch = threading.Timer(60.0 * minutes, process.kill)
        watch.start()
        for line in process.stdout:
            print(line, end="", flush=True)
            said.append(line)
        watch.cancel()
    log.write_text("".join(said))
    return process.returncode == 0, "".join(said)


def phone_answers() -> bool:
    try:
        urllib.request.urlopen(SERVER, timeout=2).close()
    except urllib.error.HTTPError:
        return True  # it answered, if not with a page
    except OSError:
        return False
    return True


def jbl_connected() -> bool:
    try:
        sys.path.insert(0, str(ROOT))
        from noise_cancelling.play.devices import output_device_names

        return any(JBL.lower() in name.lower() for name in output_device_names())
    except (OSError, RuntimeError, ImportError):
        return False


def delay_lines(said: str) -> list[str]:
    """The shortest round trip of the block sizes that had no dropouts."""
    found = []
    for line in said.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].isdigit() and parts[-1] == "none":
            delays = [float(p) for p in parts[1:4] if p != "nan"]
            if delays:
                found.append((statistics.median(delays), int(parts[0])))
    if not found:
        return ["no sweep was heard back without dropouts"]
    ms, block = min(found)
    return [f"shortest delay without dropouts: {ms:.0f} ms, at blocks of {block}"]


def hum_lines(said: str) -> list[str]:
    found = [line for line in said.splitlines() if line.startswith(("without:", "with:", "continuous following never"))]
    if not found or all(line.endswith("no check") for line in found[:2]):
        raise ValueError("no run got as far as a check")
    return found


def jbl_lines(said: str) -> list[str]:
    return [line.strip() for line in said.splitlines() if line.lstrip().startswith(("150 Hz", "300 Hz", "450 Hz"))]


def tried(name: str, command: list[str], lines: Callable[[str], list[str]], folder: Path, run: Callable) -> list[str]:
    """The step's lines for the summary, or that it failed and where to read why."""
    print(f"\n=== {name} ===", flush=True)
    log = folder / f"{name}.txt"
    try:
        well, said = run(command, MINUTES[name], log)
        if well:
            return lines(said)
        problem = (said.strip().splitlines() or ["it said nothing"])[-1]
    except (OSError, ValueError) as error:
        problem = str(error)
    return [f"FAILED: {problem} (all it said: {log})"]


def main(argv: list[str] | None = None, run: Callable = step, ready: Callable[[], bool] = phone_answers,
         jbl: Callable[[], bool] = jbl_connected, ask: Callable[[str], object] = input,
         root: Path = ROOT / "runs" / "real-tests") -> dict[str, list[str]]:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--now", action="store_true", help="do not wait for Enter")
    args = parser.parse_args(argv)
    wait = (lambda words: None) if args.now else ask
    folder = root / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    print(SETUP, flush=True)
    wait("\nPress Enter when it is set up. ")
    python = [sys.executable, "-u"]
    summary = {"delay": tried("delay", [*python, "scripts/delay_probe.py"], delay_lines, folder, run)}
    if not ready():
        setup = [*python, "scripts/prepare_phone_testbed.py", "--mac-output-volume", "40"]
        tried("setup", setup, lambda said: [], folder, run)
    if ready():
        summary["hum"] = tried("hum", [*python, "scripts/compare_following.py"], hum_lines, folder, run)
    else:
        summary["hum"] = [f"SKIPPED: the phone server does not answer (see {folder / 'setup.txt'})"]
    if jbl():
        wait("\nStop the hum on the other Mac, then press Enter. ")
        command = [*python, "-m", "noise_cancelling.join_check", "--speaker", JBL]
        summary["jbl"] = tried("jbl", command, jbl_lines, folder, run)
    else:
        summary["jbl"] = ["skipped: the JBL is not connected"]
    words = "\n".join(f"{name}:\n" + "\n".join(f"  {line}" for line in lines) for name, lines in summary.items())
    (folder / "summary.txt").write_text(words + "\n")
    print(f"\n=== summary ===\n{words}\nsaved in {folder}", flush=True)
    return summary


if __name__ == "__main__":
    main()
