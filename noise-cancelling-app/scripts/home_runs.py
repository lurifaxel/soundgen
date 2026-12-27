#!/usr/bin/env python3
"""Run always-on against noises played by the other Mac, with nobody there. Start at `main`.

    python scripts/home_runs.py http://the-other-mac.local:8766          # tones at 150, 100 and 120 Hz

For each noise: set its level from one soft reading (or the saved one), start it on the other Mac
(`noise_player.py --remote`), run `always_on.py --no-camera` for a minute, press y halfway, stop the noise, and
say what the run's log shows, with the run's own RESULT line where always_on.py gives one. The MacBook
microphone cannot tell what ears hear, so no figure of quiet is given. Delete runs/home-runs/levels.json when a
Mac has moved.

Only run it once the person has said both Macs are set up: it makes sounds.
"""

from __future__ import annotations

import argparse
import json
import os
import pty
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from noise_cancelling.listen.hum_check import a_weight  # noqa: E402

RATE = 48_000
SOFT, LOUDEST = 8, 60  # the player's volume for the reading, and its own limit
TONE_DBFS = -50.0  # the strongest tone at the MacBook microphone: the hum axel accepted read -45
MOST_A_DBFS = -68.0  # and never louder than this by ear (A-weighted), whatever the player's number
SILENT_DBFS = -90.0  # the microphone gives nothing: no permission, or the wrong input
RUNS = APP / "runs" / "home-runs"
DUCKED = APP / "runs" / "user" / "20261227-220244-426740" / "report.json"  # where the anti-tone ducked


def levels(sound: np.ndarray, quiet: np.ndarray) -> tuple[float, float]:
    """(strongest tone from 90 to 400 Hz, A-weighted level of what `sound` adds to `quiet`), in dBFS."""
    window = np.hanning(sound.size)
    peaks = 2.0 * np.abs(np.fft.rfft(sound * window, 4 * sound.size)) / window.sum()
    hz = np.fft.rfftfreq(4 * sound.size, 1 / RATE)
    tone = peaks[(hz >= 90) & (hz <= 400)].max()

    def weighed(x: np.ndarray) -> float:
        power = np.abs(np.fft.rfft(x)) ** 2 * 2 / x.size**2
        return float(np.sum(power * a_weight(np.fft.rfftfreq(x.size, 1 / RATE))))

    added = max(weighed(sound) - weighed(quiet), 1e-15)
    return float(20 * np.log10(max(tone, 1e-9))), float(10 * np.log10(added))


def volume_for(tone_db: float, a_db: float, read_at: int = SOFT) -> tuple[int, str]:
    """The player's volume from one reading (its level is a plain factor on the sound), and why that one."""
    for_tone = read_at * 10 ** ((TONE_DBFS - tone_db) / 20)
    for_ears = read_at * 10 ** ((MOST_A_DBFS - a_db) / 20)
    volume, why = min((for_tone, "its tone is strong enough"), (for_ears, "any louder would be too loud"),
                      (LOUDEST, "the player's limit"))
    return max(1, int(volume)), why


def record(seconds: float) -> np.ndarray:
    import sounddevice

    from noise_cancelling.play.devices import resolve_input_device

    sound = sounddevice.rec(int(seconds * RATE), samplerate=RATE, channels=1,
                            device=resolve_input_device("MacBook Pro Microphone"))
    sounddevice.wait()
    return np.asarray(sound[:, 0], dtype=float)


def ask(url: str, play: str | float | None, volume: int) -> dict:
    body = json.dumps({"play": play, "volume": volume}).encode()
    request = urllib.request.Request(f"{url}/command", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def level_for(url: str, noise: str | float) -> tuple[int, str]:
    """The saved level for this noise, or one from 2 s of silence and 3 s of it played softly."""
    saved_in = RUNS / "levels.json"
    saved = json.loads(saved_in.read_text()) if saved_in.exists() else {}
    if str(noise) in saved:
        return saved[str(noise)], "as saved"
    quiet = record(2.0)
    if 20 * np.log10(max(float(np.std(quiet)), 1e-9)) < SILENT_DBFS:
        raise SystemExit("the microphone gives nothing: check the Mac's input and its permission")
    ask(url, noise, SOFT)
    time.sleep(1.0)
    tone, loud = levels(record(3.0), quiet)
    volume, why = volume_for(tone, loud)
    why = f"{why} (at {SOFT}: tone {tone:.0f} dB, by ear {loud:.0f} dB)"
    RUNS.mkdir(parents=True, exist_ok=True)
    saved_in.write_text(json.dumps({**saved, str(noise): volume}, indent=2))
    return volume, why


def drive(command: list[str], screen: Path, seconds: float, full_at: float) -> int:
    """Run `command` in a terminal of its own, press y after `full_at` s and q after `seconds`. Its exit code."""
    ours, theirs = pty.openpty()
    with screen.open("wb") as out:
        process = subprocess.Popen(command, stdin=theirs, stdout=out, stderr=subprocess.STDOUT, cwd=APP,
                                   env={**os.environ, "PYTHONUNBUFFERED": "1"})
        try:
            began, keys = time.monotonic(), [(full_at, b"y"), (seconds, b"q")]
            while process.poll() is None:
                if keys and time.monotonic() - began >= keys[0][0]:
                    os.write(ours, keys.pop(0)[1])
                if time.monotonic() - began > seconds + 30:
                    process.terminate()
                time.sleep(0.2)
        finally:
            if process.poll() is None:
                process.kill()
            os.close(ours)
            os.close(theirs)
    return process.returncode


def summary(history: list[dict]) -> dict:
    """What an always-on log shows: the hums taken, when it played, and what went wrong."""
    seconds = [entry for entry in history if entry["kind"] == "second"]
    playing = [entry["t"] for entry in seconds
               if any(abs(complex(*tone["command"]["complex"])) > 0 for tone in entry["tones"])]
    heard = [entry for entry in history if entry["kind"] == "hearing"]
    return {
        "taken_hz": [round(e["hz"], 1) for e in history if e["kind"] == "tested" and not e["bad"]],
        "refused": [f"{e['hz']:.0f} Hz: {e['bad']}" for e in history if e["kind"] == "tested" and e["bad"]],
        "playing_from_sec": round(playing[0]) if playing else None,
        "playing_share_after": round(len(playing) / len([e for e in seconds if e["t"] >= playing[0]]), 2)
        if playing else 0.0,
        "interrupted": [e.get("why", e["kind"]) for e in history if e["kind"] in ("spoiled", "test spoiled")],
        "last_line": heard[-1]["line"] if heard else "",
    }


def command_for(noise: str | float, seconds: float, script: Path = APP / "scripts" / "always_on.py") -> list[str]:
    """always_on.py, asking it to judge the run itself if it knows how."""
    command = [sys.executable, str(script), "--no-camera"]
    if isinstance(noise, float) and "--expect" in script.read_text():
        command += ["--seconds", f"{seconds:g}", "--expect", f"{noise:g}"]
    return command


def one(url: str, noise: str | float, seconds: float) -> dict:
    volume, why = level_for(url, noise)
    print(f"{noise}: the other Mac at {volume}, {why}", flush=True)
    before = set((APP / "runs" / "always-on").glob("*"))
    folder = RUNS / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    try:
        ask(url, noise, volume)
        command = command_for(noise, seconds)
        own_end = "--seconds" in command  # then q is only in case it does not stop
        code = drive(command, folder / "screen.txt", seconds + 15 if own_end else seconds, full_at=seconds / 2)
    finally:
        ask(url, None, 0)
    new = sorted(set((APP / "runs" / "always-on").glob("*")) - before)
    found = {"noise": noise, "volume": volume, "why": why, "exit_code": code, "run": new[-1].name if new else None}
    if new and (new[-1] / "report.json").exists():
        report = json.loads((new[-1] / "report.json").read_text())
        found |= summary(report["history"]) | {"its_own": report.get("summary")}
    (folder / "summary.json").write_text(json.dumps(found, indent=2))
    print(json.dumps(found, indent=2), flush=True)
    return found


def timing_of(url: str, report: Path) -> str:
    """Press again what was pressed in a by-ear run at 100 Hz, and say whether the anti-tone kept its timing."""
    volume, why = level_for(url, 100.0)
    print(f"by ear at 100 Hz: the other Mac at {volume}, {why}", flush=True)
    try:
        ask(url, 100.0, volume)
        time.sleep(3.0)
        done = subprocess.run([sys.executable, str(APP / "scripts" / "by_ear_timing.py"), str(report)], cwd=APP,
                              capture_output=True, text=True, timeout=600, check=False)
    finally:
        ask(url, None, 0)
    lines = (done.stdout + done.stderr).strip().splitlines() or ["no output"]
    result = next((line for line in lines if line.startswith("RESULT")), f"RESULT: FAIL {lines[-1]}")
    print(result, flush=True)
    return result


def mac_profile() -> str:
    """This Mac's own speakers to its own microphone, soft sounds for under a minute. The other Mac is silent."""
    done = subprocess.run([sys.executable, str(APP / "scripts" / "mac_profile.py"), "--yes"], cwd=APP,
                          capture_output=True, text=True, timeout=180, check=False)
    said = (done.stdout + done.stderr).strip() or "no output"
    print(said if done.returncode == 0 else f"mac_profile.py failed: {said[-500:]}", flush=True)
    return said


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("player", help="the address noise_player.py --remote printed")
    parser.add_argument("noises", nargs="*", default=["150", "100", "120"], help="pitches in Hz, or files from sounds/")
    parser.add_argument("--seconds", type=float, default=60.0, help="of always-on for each")
    parser.add_argument("--replay", type=Path, default=DUCKED, help="a by-ear run to press again (timing check)")
    args = parser.parse_args(argv)
    awake = subprocess.Popen(["caffeinate", "-dimsu", "-w", str(os.getpid())]) if sys.platform == "darwin" else None
    try:
        for noise in args.noises:
            one(args.player.rstrip("/"), noise if noise.endswith(".wav") else float(noise), args.seconds)
        if args.replay.exists():
            timing_of(args.player.rstrip("/"), args.replay)
        mac_profile()
    finally:
        if awake:
            awake.terminate()


if __name__ == "__main__":
    main()
