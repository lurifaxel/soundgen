#!/usr/bin/env python3
"""Run always-on against noises played by the other Mac, with nobody there. Start at `main`.

    python scripts/home_runs.py http://the-other-mac.local:8766          # tones at 150, 100 and 120 Hz

For each noise: set its level from one soft reading (or the saved one), start it on the other Mac
(`noise_player.py --remote`), run `always_on.py --no-camera` for a minute, press y halfway, stop the noise, and
say what the run's log shows, with the run's own RESULT line where always_on.py gives one. The MacBook
microphone cannot tell what ears hear. Where a phone answers (its page open, lying where the head usually is),
it stands in for an ear: the run switches the anti-tone off and on, and the tone is measured there both ways.
Then `phone_beside.py --yes` cancels the same tone beside that phone, and a list at the end compares the two.
Delete runs/home-runs/levels.json when a
Mac has moved.

Only run it once the person has said both Macs are set up: it makes sounds.
"""

from __future__ import annotations

import argparse
import json
import os
import pty
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from noise_cancelling.always_on.verdict import verdict  # noqa: E402
from noise_cancelling.listen.hum_check import a_weight  # noqa: E402

RATE = 48_000
SOFT, LOUDEST = 8, 60  # the player's volume for the reading, and its own limit
TONE_DBFS = -50.0  # the strongest tone at the MacBook microphone: the hum axel accepted read -45
MOST_A_DBFS = -68.0  # and never louder than this by ear (A-weighted), whatever the player's number
SILENT_DBFS = -90.0  # the microphone gives nothing: no permission, or the wrong input
RUNS = APP / "runs" / "home-runs"
PHONE_URL, PHONE_WAIT_SEC, HEAR_SEC = "http://127.0.0.1:8765", 10.0, 5.0
BESIDE_SEC, BESIDE_MOST_SEC = 20.0, 240.0  # two checks at the phone; it may first wait and listen in silence
# With a phone, seconds from the start of always_on.py: y, then listen with the anti-tone on, o, listen without, o.
FULL_AT, ON_AT, OFF_KEY_AT, OFF_AT, ON_KEY_AT, PHONE_RUN_SEC = 35.0, 44.0, 52.0, 56.0, 64.0, 75.0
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


def heard(sound: np.ndarray, quiet: np.ndarray, noise: str | float) -> tuple[float, float]:
    """(the tone's level, how loud by ear) of what is being played. A pitch is judged by its tone alone: whatever
    else sounds in the room during the reading is not ours, and would turn it down to next to nothing."""
    if isinstance(noise, str):
        return levels(sound, quiet)
    tone = level_at(sound, RATE, noise)
    return tone, float(tone + 10 * np.log10(a_weight(noise)) - 3.0)  # -3: from the amplitude to the level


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
    tone, loud = heard(record(3.0), quiet, noise)
    volume, why = volume_for(tone, loud)
    why = f"{why} (at {SOFT}: tone {tone:.0f} dB, by ear {loud:.0f} dB)"
    RUNS.mkdir(parents=True, exist_ok=True)
    saved_in.write_text(json.dumps({**saved, str(noise): volume}, indent=2))
    return volume, why


def drive(command: list[str], screen: Path, seconds: float, presses: list[tuple[float, bytes]],
          also: list | None = None) -> int:
    """Run `command` in a terminal of its own, press each key when its second comes and q after `seconds`, and
    start each (second, function) of `also` beside it. The command's exit code."""
    ours, theirs = pty.openpty()
    with screen.open("wb") as out:
        process = subprocess.Popen(command, stdin=theirs, stdout=out, stderr=subprocess.STDOUT, cwd=APP,
                                   env={**os.environ, "PYTHONUNBUFFERED": "1"})
        beside: list[threading.Thread] = []
        try:
            began, keys, others = time.monotonic(), [*presses, (seconds, b"q")], list(also or [])
            while process.poll() is None:
                since = time.monotonic() - began
                if keys and since >= keys[0][0]:
                    os.write(ours, keys.pop(0)[1])
                if others and since >= others[0][0]:
                    beside.append(threading.Thread(target=others.pop(0)[1], daemon=True))
                    beside[-1].start()
                if since > seconds + 30:
                    process.terminate()
                time.sleep(0.1)
        finally:
            if process.poll() is None:
                process.kill()
            os.close(ours)
            os.close(theirs)
            for thread in beside:
                thread.join(60)
    return process.returncode


def answering_phone():
    """The phone, if its page is sending within a few seconds, or None."""
    from noise_cancelling.phone.client import STEADY_MIC, Phone
    from noise_cancelling.user_mode import phone_page

    try:
        phone_page.start_server(RUNS / "phone_server.log", PHONE_URL)  # leaves a running one alone
        phone_page.wait_for_server(PHONE_URL)
        until = time.monotonic() + PHONE_WAIT_SEC
        while not phone_page.phone_ready(PHONE_URL):
            if time.monotonic() > until:
                return None
            time.sleep(0.5)
        phone = Phone(PHONE_URL, APP, STEADY_MIC)
        phone.prepare()
    except (RuntimeError, OSError) as problem:
        print(f"no phone: {problem}", flush=True)
        return None
    return phone


def level_at(sound: np.ndarray, rate: int, hz: float) -> float:
    """The tone at `hz` in `sound`, in dB of full scale."""
    window = np.hanning(sound.size)
    peaks = 2.0 * np.abs(np.fft.rfft(sound * window, 4 * sound.size)) / window.sum()
    near = np.abs(np.fft.rfftfreq(4 * sound.size, 1 / rate) - hz) <= 3.0
    return float(20 * np.log10(max(peaks[near].max(), 1e-9)))


def quieter_at_phone(heard: dict, hz: float) -> dict:
    """What the phone's two recordings, {"on": (sound, rate), "off": ...}, say about the tone."""
    if not all(isinstance(heard.get(which), tuple) for which in ("on", "off")):
        return {"skipped": "; ".join(f"{which}: {heard.get(which, 'not recorded')}" for which in ("on", "off"))}
    on, off = (level_at(np.asarray(sound, dtype=float), int(rate), hz) for sound, rate in (heard["on"], heard["off"]))
    return {"on_db": round(on, 1), "off_db": round(off, 1), "quieter_db": round(off - on, 1)}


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


def always_on(noise: str | float, seconds: float, screen: Path) -> tuple[int, dict | None]:
    """One run, with the phone's measurement where there is one. Its exit code and what the phone says."""
    phone = answering_phone() if isinstance(noise, float) else None
    if not phone:
        command = command_for(noise, seconds)
        own_end = "--seconds" in command  # then q is only in case it does not stop
        return drive(command, screen, seconds + 15 if own_end else seconds, [(seconds / 2, b"y")]), None
    from noise_cancelling.live_ears_raw import record_sound

    heard: dict = {}
    listen = [(at, lambda which=which: heard.update({which: record_sound(phone, HEAR_SEC)}))
              for at, which in ((ON_AT, "on"), (OFF_AT, "off"))]
    command = [sys.executable, str(APP / "scripts" / "always_on.py"), "--no-camera"]
    code = drive(command, screen, PHONE_RUN_SEC,
                 [(FULL_AT, b"y"), (OFF_KEY_AT, b"o"), (ON_KEY_AT, b"o")], listen)
    return code, quieter_at_phone(heard, noise)


def beside(screen: Path) -> dict:
    """`phone_beside.py` on the tone that is playing, with nobody there: what it says it took off at the phone."""
    command = [sys.executable, str(APP / "scripts" / "phone_beside.py"), "--yes", "--seconds", f"{BESIDE_SEC:g}",
               "--no-camera"]
    drive(command, screen, BESIDE_MOST_SEC, [])
    return beside_said(screen.read_text(errors="replace"))


def beside_said(screen: str) -> dict:
    """The middle of its checks at the phone, and its RESULT line."""
    gains = [float(found) for found in re.findall(r"at the phone: (-?[\d.]+) dB quieter with the anti-tone on", screen)]
    result = next((line for line in reversed(screen.splitlines()) if line.startswith("RESULT")),
                  "RESULT: FAIL: it ended without a result")
    return {"quieter_db": round(float(np.median(gains)), 1) if gains else None, "result": result}


def compared(runs_found: list[dict]) -> str:
    """One line for each tone: dB quieter at the phone with always-on, and with phone_beside."""
    def said(part: object) -> str:
        db = part.get("quieter_db") if isinstance(part, dict) else None
        return "not measured" if db is None else f"{db:.1f} dB"

    return "\n".join(f"{run['noise']:g} Hz: always-on {said(run.get('phone'))}, phone beside {said(run.get('beside'))}"
                     for run in runs_found if isinstance(run.get("noise"), float))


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
        code, at_phone = always_on(noise, seconds, folder / "screen.txt")
        besides = beside(folder / "beside.txt") if at_phone else None  # the same tone, level and spot
    finally:
        ask(url, None, 0)
    new = sorted(set((APP / "runs" / "always-on").glob("*")) - before)
    found = {"noise": noise, "volume": volume, "why": why, "exit_code": code, "run": new[-1].name if new else None,
             "phone": at_phone or "none answered",
             "beside": besides}
    if new and (new[-1] / "report.json").exists():
        report = json.loads((new[-1] / "report.json").read_text())
        found |= summary(report["history"]) | {"its_own": report.get("summary")}
        if at_phone:  # judged without the seconds it was switched off for the phone
            on = [e for e in report["history"] if e.get("silent") != "switched off"]
            found["result"] = verdict(on, noise)[0]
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
        runs_found = [one(args.player.rstrip("/"), noise if noise.endswith(".wav") else float(noise), args.seconds)
                      for noise in args.noises]
        if args.replay.exists():
            timing_of(args.player.rstrip("/"), args.replay)
        mac_profile()
        print("quieter at the phone:\n" + compared(runs_found), flush=True)
    finally:
        if awake:
            awake.terminate()


if __name__ == "__main__":
    main()
