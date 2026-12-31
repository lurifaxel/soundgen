#!/usr/bin/env python3
"""The one sitting of real tests, on the main Mac. What each step settles: docs/real-tests.md.

    python scripts/real_tests.py          # or double-click RealTests.command
    python scripts/real_tests.py --ears   # only the part that needs you

First the person sets up: the other Mac runs Player.command (`noise_player.py --remote`), and the phone scans a
code and is propped where one ear would be. Then, with nobody there (about 20 minutes), this Mac tells the other
what to play and runs: delay probe, always-on (new tone), phone beside, always-on (kept tone), continuous
following against without, the native Mac app, and the JBL join check if a JBL is connected. A step that fails
does not stop the next.
Then it beeps and waits for the part that needs ears and hands (about 5 minutes; answers are saved).
The phone is the Pixel.

It ends with a few lines for each step, also saved with everything printed in `runs/real-tests/<time>/`.
"""

from __future__ import annotations

import argparse
import re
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
sys.path.insert(0, str(ROOT))
SERVER = "http://127.0.0.1:8765"
PLAYER = "http://axels-MacBook-Pro-for-Steep.local:8766"  # the other Mac
JBL = "JBL Flip"
TONE_HZ, HUM = 150.0, "machine-hum-120Hz.wav"
SETUP = """Set up:
  Other Mac: double-click noise-cancelling-app/Player.command and leave it.
  This Mac: where it normally stands, on power.
  Phone (the Pixel): on the same Wi-Fi. Scan the code shown next (if one is), tap Start microphone,
         then prop it where one of your ears would be, screen on."""
MINUTES = {"setup": 3, "delay": 3, "new tone": 5, "phone beside": 6, "kept tone": 3, "hum": 12,
           "mac app build": 10, "mac app": 4, "jbl": 4}
EARS = """
--- The part that needs you (about 5 minutes) ---
The other Mac plays a tone and this Mac starts quieting it.
  1. As the quiet comes in: any click or thump? Is it quieter?
     Once a minute the hum may come back a little for two seconds: the app is checking.
  2. Move this Mac a hand's width sideways and listen for a minute. It should check the speakers again
     and get quiet by itself. Then press q."""
QUESTIONS = (("onset", "Was there a click or thump as it came in? "), ("quieter", "Was it quieter? "),
             ("moved", "After moving the Mac, did it get quiet again by itself? "),
             ("dip", "Did you notice the hum coming back for a moment now and then, and did it bother you? "))
RULER = "Ruler check of the camera (5 min, no sound, needs a ruler, saves video of you)? [y/N] "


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


def by_hand(command: list[str]) -> None:
    """Run a command that asks for keys or Enter, with the terminal as it is."""
    subprocess.run(command, cwd=ROOT, check=False)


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
        from noise_cancelling.play.devices import output_device_names

        return any(JBL.lower() in name.lower() for name in output_device_names())
    except (OSError, RuntimeError, ImportError):
        return False


class Player:
    """The other Mac's `noise_player.py --remote`."""

    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")
        sys.path.insert(0, str(ROOT / "scripts"))
        import home_runs

        self._home = home_runs
        (home_runs.RUNS / "levels.json").unlink(missing_ok=True)  # a Mac may have moved since

    def play(self, noise: str | float) -> None:
        volume, why = self._home.level_for(self.url, noise)
        print(f"{noise}: the other Mac at {volume}, {why}", flush=True)
        self._home.ask(self.url, noise, volume)

    def stop(self) -> None:
        self._home.ask(self.url, None, 0)


def phone_page(folder: Path) -> tuple[str, subprocess.Popen | None]:
    """Have a phone sending: the hosted page, or else the Mac's own. What happened, and the server to stop."""
    from noise_cancelling.user_mode.phone_page import phone_ready

    if phone_ready(SERVER):
        return "a phone page was already running (the hosted page was not tried)", None
    for name, more in (("hosted page", ["--hosted"]), ("Mac's own page", [])):
        server = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "web_phone.py"), "--restart", *more],
                                  cwd=ROOT)
        until = time.monotonic() + 180
        while server.poll() is None and time.monotonic() < until:
            if phone_ready(SERVER):
                return f"PASS: the {name} connected" if more else f"connected with the {name}", server
            time.sleep(1.0)
        server.terminate()
        print(f"the {name} did not connect", flush=True)
    return "FAILED: no phone connected", None


def damaged() -> str:
    """The phone page's count of damaged stretches of sound."""
    from noise_cancelling.user_mode.phone_page import server_state

    def find(node: object) -> object:
        if isinstance(node, dict):
            if "damaged_count" in node:
                return node
            return next((found for value in node.values() if (found := find(value)) is not None), None)
        return None

    found = find(server_state(SERVER))
    if not found:
        return "not reported"
    return f"{found['damaged_count']} damaged stretches {found.get('damaged_why') or ''}".strip()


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


def run_lines(said: str) -> list[str]:
    """What an always-on or phone-beside run said of itself."""
    found = [line for line in said.splitlines() if line.startswith(("RESULT", "sound delay"))]
    if not any(line.startswith("RESULT") for line in found):
        raise ValueError("it ended without a result")
    if anew := said.count("no longer sounds as it did"):
        found.append(f"checked the speakers anew {anew} time(s) although nothing was moved")
    if "keeping more of it in hand" in said:
        found.append("the small sound buffer dropped out, so it went over to the large one")
    return found


def hum_lines(said: str) -> list[str]:
    found = [line for line in said.splitlines() if line.startswith(("without:", "with:", "continuous following never"))]
    if not found or all(line.endswith("no check") for line in found[:2]):
        raise ValueError("no run got as far as a check")
    taken = sorted({int(ms) for ms in re.findall(r"taking (\d+) ms from speakers", said)})
    if taken:
        found.append("delay taken: " + ", ".join(f"{ms} ms" for ms in taken)
                     + (" (exactly 200 means it was not read)" if taken == [200] else ""))
    return found


def jbl_lines(said: str) -> list[str]:
    return [line.strip() for line in said.splitlines() if line.lstrip().startswith(("150 Hz", "300 Hz", "450 Hz"))]


def mac_app_lines(said: str) -> list[str]:
    """Whether the native app played against the hum, and how it ended."""
    ended = [line for line in said.splitlines() if line.startswith(("DONE:", "FAIL:"))]
    passed = "playing against: 120 Hz" in said
    return [f"{'PASS' if passed else 'FAIL'}: {'' if passed else 'never '}playing against 120 Hz", *ended]


def tried(name: str, command: list[str], lines: Callable[[str], list[str]], folder: Path, run: Callable) -> list[str]:
    """The step's lines for the summary, or that it failed and where to read why."""
    print(f"\n=== {name} ===", flush=True)
    log = folder / f"{name.replace(' ', '-')}.txt"
    try:
        well, said = run(command, MINUTES[name], log)
        if well:
            return lines(said)
        problem = (said.strip().splitlines() or ["it said nothing"])[-1]
    except (OSError, ValueError) as error:
        problem = str(error)
    return [f"FAILED: {problem} (all it said: {log})"]


def unattended(player: Player, folder: Path, run: Callable, ready: Callable[[], bool],
               jbl: Callable[[], bool]) -> dict[str, list[str]]:
    python = [sys.executable, "-u"]
    always_on = [*python, "scripts/always_on.py", "--no-camera", "--expect", f"{TONE_HZ:g}", "--seconds"]
    beside = [*python, "scripts/phone_beside.py", "--yes", "--seconds", "20", "--no-camera"]
    player.stop()
    summary = {"delay": tried("delay", [*python, "scripts/delay_probe.py"], delay_lines, folder, run)}

    def with_noise(name: str, noise: str | float, command: list[str], lines: Callable) -> None:
        try:
            player.play(noise)
            summary[name] = tried(name, command, lines, folder, run)
        except (OSError, SystemExit) as problem:
            summary[name] = [f"SKIPPED: no noise from the other Mac: {problem}"]

    with_noise("new tone", TONE_HZ, [*always_on, "180"], run_lines)
    if ready():
        with_noise("phone beside", TONE_HZ, beside, run_lines)  # also keeps the setting for the next step
        with_noise("kept tone", TONE_HZ, [*always_on, "60"], run_lines)
        with_noise("hum", HUM, [*python, "scripts/compare_following.py"], hum_lines)
    else:
        for name in ("phone beside", "kept tone", "hum"):
            summary[name] = ["SKIPPED: the phone server does not answer"]
    player.stop()
    built = tried("mac app build", ["bash", "mac/build_app.sh"], lambda said: [], folder, run)  # no noise: heavy work
    if built:
        summary["mac app"] = built
    else:
        app = "mac/build/Quiet.app/Contents/MacOS/Quiet"
        with_noise("mac app", 120.0, [app, "--unattended", "90"], mac_app_lines)
        player.stop()
    if jbl():
        command = [*python, "-m", "noise_cancelling.join_check", "--speaker", JBL]
        summary["jbl"] = tried("jbl", command, jbl_lines, folder, run)
    return summary


def with_ears(player: Player, ask: Callable[[str], str], hands: Callable) -> dict[str, list[str]]:
    python = sys.executable
    print(EARS, flush=True)
    ask("\aPress Enter to start. ")
    try:
        player.play(TONE_HZ)
        hands([python, "scripts/always_on.py"])
        summary = {"ears": [f"{name}: {ask(question).strip() or '-'}" for name, question in QUESTIONS]}
    finally:
        player.stop()
    if ask(RULER).strip().lower() == "y":
        hands([python, "-m", "noise_cancelling.see.ruler_check", "--save-video"])
        summary["ruler"] = ["run: see the newest folder in runs/ruler/"]
    return summary


def set_aside(kept: Path) -> None:
    """Settings kept where the Mac stood before would pass for new ones: move them out of the way."""
    if kept.is_file():
        kept.rename(kept.with_name(f"{kept.stem}-before-{time.strftime('%Y%m%d-%H%M%S')}.json"))
        print(f"set aside the settings kept from earlier: {kept.parent.name}/{kept.name}", flush=True)


def save(summary: dict[str, list[str]], folder: Path) -> None:
    words = "\n".join(f"{name}:\n" + "\n".join(f"  {line}" for line in lines) for name, lines in summary.items())
    (folder / "summary.txt").write_text(words + "\n")
    print(f"\n=== summary ===\n{words}\nsaved in {folder}", flush=True)


def main(argv: list[str] | None = None, run: Callable = step, ready: Callable[[], bool] = phone_answers,
         jbl: Callable[[], bool] = jbl_connected, ask: Callable[[str], str] = input,
         root: Path = ROOT / "runs" / "real-tests", player: Player | None = None, hands: Callable = by_hand,
         connect: Callable = phone_page,
         kept: Path = ROOT / "runs" / "always-on" / "settings.json") -> dict[str, list[str]]:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", default=PLAYER, help="the address noise_player.py --remote printed")
    parser.add_argument("--ears", action="store_true", help="only the part that needs you")
    parser.add_argument("--unattended", action="store_true", help="only the part that needs nobody, no questions")
    args = parser.parse_args(argv)
    folder = root / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    player = player or Player(args.player)
    try:
        player.stop()  # silent, and fails here if the other Mac does not answer
    except OSError as problem:
        raise SystemExit(f"the other Mac's player does not answer at {args.player}: {problem}\n"
                         "Start Player.command there, or give the address it prints with --player.") from None
    awake = subprocess.Popen(["caffeinate", "-dimsu"]) if sys.platform == "darwin" else None
    summary: dict[str, list[str]] = {}
    server = None
    try:
        if not args.ears:
            set_aside(kept)
            print(SETUP, flush=True)
            said, server = connect(folder)
            summary["phone page"] = [said]
            if not args.unattended:
                ask("\nPress Enter when the phone is propped, then leave the desk until the beep. ")
            summary |= unattended(player, folder, run, ready, jbl)
            summary["phone sound"] = [damaged()]
            save(summary, folder)
        if not args.unattended:
            summary |= with_ears(player, ask, hands)
            save(summary, folder)
    finally:
        if server:
            server.terminate()
        if awake:
            awake.terminate()
    return summary


if __name__ == "__main__":
    main()
