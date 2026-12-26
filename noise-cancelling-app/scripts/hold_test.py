#!/usr/bin/env python3
"""Can the phone be put away once live cancelling has settled, with the Mac's microphone following the noise?

    python scripts/hold_test.py --player http://other-mac.local:8766     # as for live_series.py

For each tone: the Mac measures how its own anti-tone reaches its microphone, live mode settles on the phone,
and from then on the phone only measures. At 0, 1, 3 and 8 minutes it hears the anti-tone as it is following
the Mac's microphone, then as it was frozen, then none. Saved in `runs/live/hold-<time>/`.
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import statistics
import time
from collections import deque
from datetime import UTC, datetime

import numpy as np
import sounddevice
from live_series import (
    APP_ROOT,
    SAMPLE_RATE,
    STEADY_MIC,
    Live,
    Phone,
    Player,
    ToneSet,
    ensure_macos_output_volume,
    lower_output_volume,
    resolve_output_device,
    route_macos_output,
)

from noise_cancelling.play.mac_audio import MacAudio

MARKS_SEC = (0.0, 60.0, 180.0, 480.0)  # the other Mac plays for ten minutes, settling included
STATES = (("followed", 8.0), ("frozen", 8.0), ("off", 6.0))  # what the phone hears at each mark
SETTLE_SEC = 45.0
WINDOW_SEC = 2.0  # of the Mac's microphone, for each reading of the noise
FIT_SEC = 10.0  # the noise's turning is fitted over this much, and carried forward to now
PROBE = 0.05
DELAY_SEC = 0.05  # from setting a command to hearing it at the Mac's microphone


class Follower:
    """How far the noise has turned at the Mac's microphone since the start, carried forward to now."""

    def __init__(self) -> None:
        self.first: complex | None = None
        self.seen: deque[tuple[float, float]] = deque()  # time, turn in radians, unwrapped

    def add(self, at: float, noise: complex) -> None:
        if self.first is None:
            self.first = noise
        turn = cmath.phase(noise / self.first)
        if self.seen:
            last = self.seen[-1][1]
            turn = last + (turn - last + math.pi) % (2.0 * math.pi) - math.pi
        self.seen.append((at, turn))
        while self.seen[0][0] < at - FIT_SEC:
            self.seen.popleft()

    def turn(self, at: float) -> float:
        if len(self.seen) < 4:
            return self.seen[-1][1] if self.seen else 0.0
        times, turns = zip(*self.seen, strict=True)
        slope, start = np.polyfit(times, turns, 1)
        return float(start + slope * at)


def as_heard(commands: list[tuple[float, complex]], start: float, end: float) -> complex:
    """What a window of the microphone makes of commands that changed within it: their Hann-weighted mean."""
    at = np.linspace(start, end, 80)[1:-1] - DELAY_SEC
    weights = np.hanning(80)[1:-1]
    index = np.clip(np.searchsorted([t for t, _ in commands], at, side="right") - 1, 0, None)
    values = np.array([c for _, c in commands])[index]
    return complex(np.sum(weights * values) / np.sum(weights))


def refer_to_clock(anti: ToneSet, frequency: float, amplitude: float, phase: float) -> float:
    """Say the sounding tone's phase against the stream's sample clock, without changing the sound."""
    with anti._lock:
        clock = (2.0 * math.pi * frequency * anti.sample_index / anti.sample_rate) % (2.0 * math.pi)
        phase += anti.carried[0] - clock
        anti.carried[0] = clock
        anti.tones[0] = (frequency, amplitude, phase)
    return phase


def path_to_mic(mac: MacAudio, anti: ToneSet, frequency: float) -> complex:
    """What one unit of anti-tone command adds at the Mac's microphone. Nothing else may be sounding."""
    anti.align(0, frequency)
    anti.set(0, frequency, PROBE, 0.0)
    time.sleep(WINDOW_SEC + 6.0)  # the microphone's level takes some seconds to settle
    heard = mac.tone(frequency, WINDOW_SEC)[0]
    anti.set(0, frequency, 0.0)
    return heard / PROBE


def hold(mac: MacAudio, anti: ToneSet, phone: Phone, path: complex, command: tuple, tell) -> dict:
    """Follow the noise by the Mac's microphone, and listen at the phone at each mark."""
    frequency, amplitude, phase = command
    follower, log, marks = Follower(), [], []
    now = {"state": "followed", "since": -WINDOW_SEC, "phase": phase}
    commands = [(-10.0, amplitude * cmath.exp(1j * phase))]  # what was asked of the anti-tone, and when
    began = mac.heard_samples / SAMPLE_RATE

    def clock() -> float:
        return mac.heard_samples / SAMPLE_RATE - began

    def play(level: float, angle: float) -> None:
        now["phase"] = angle
        anti.set(0, frequency, level, angle)
        commands.append((clock(), level * cmath.exp(1j * angle)))

    def step() -> None:
        t = clock()
        if t - now["since"] >= WINDOW_SEC + 0.3:  # the whole window heard one state
            heard, middle = mac.tone(frequency, WINDOW_SEC)
            middle -= began
            sounding = as_heard(commands, middle - WINDOW_SEC / 2, middle + WINDOW_SEC / 2)
            noise = heard - path * sounding
            follower.add(middle, noise)
            log.append({"t": round(t, 1), "state": now["state"], "noise": abs(noise), "anti": abs(path * sounding),
                        "turn_deg": round(math.degrees(follower.seen[-1][1]), 1), "slips": mac.slips})
        if now["state"] == "followed":
            play(amplitude, phase + follower.turn(t))

    def wait(seconds: float) -> None:
        until = clock() + seconds
        while clock() < until:
            step()
            time.sleep(0.4)

    def switch(state: str) -> None:
        now.update(state=state, since=clock())
        angle = phase + follower.turn(clock()) if state == "followed" else phase
        play(0.0 if state == "off" else amplitude, angle)

    for mark in MARKS_SEC:
        wait(mark - clock())
        levels = {}
        for state, seconds in STATES:
            switch(state)
            levels[state] = phone_level_while(phone, seconds, step)
        switch("followed")
        result = {"minutes": mark / 60.0, "followed_db": round(levels["off"] - levels["followed"], 1),
                  "frozen_db": round(levels["off"] - levels["frozen"], 1),
                  "turn_deg": round(math.degrees(follower.turn(clock())), 1), "phone_dbfs": levels}
        marks.append(result)
        tell(f"{frequency:.2f} Hz after {mark / 60:.0f} min: followed {result['followed_db']} dB quieter, "
             f"frozen {result['frozen_db']} dB, noise turned {result['turn_deg']} degrees")
    return {"marks": marks, "log": log}


def phone_level_while(phone: Phone, seconds: float, step) -> float:
    began, levels = time.monotonic(), {}
    while time.monotonic() - began < seconds:
        step()
        time.sleep(0.2)
        bank = phone.tone_bank()
        if bank and bank.get("tones") and time.monotonic() - began > 2.5:
            levels[bank["window_start_sample"]] = bank["tones"][0]["magnitude_dbfs"]
    return statistics.median(levels.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", required=True)
    parser.add_argument("--tones", default="150,100,200")
    parser.add_argument("--volume", type=int, default=55, choices=range(0, 76), metavar="0-75")
    args = parser.parse_args()

    route_macos_output("MacBook Pro Speakers")
    lower_output_volume(args.volume)
    ensure_macos_output_volume(args.volume)
    anti = ToneSet(SAMPLE_RATE, 1)
    mac = MacAudio(anti)
    speakers = resolve_output_device("MacBook Pro Speakers", role="anti")[0]
    microphone = sounddevice.query_devices("MacBook Pro Microphone", "input")["index"]
    phone, player = Phone("http://127.0.0.1:8765", APP_ROOT, STEADY_MIC), Player(args.player)
    folder = APP_ROOT / "runs" / "live" / f"hold-{datetime.now(UTC):%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    stream = mac.open(microphone, speakers)
    try:
        stream.start()
        for tone in args.tones.split(","):
            player.play(None, 0)
            time.sleep(1.0)
            path = path_to_mic(mac, anti, float(tone))
            player.play(float(tone), 60)
            time.sleep(1.0)
            session = Live(phone, anti, max_tones=1)
            session.silence = lambda: None  # keep sounding when the settling ends
            session.listen()
            until = time.monotonic() + SETTLE_SEC
            session.run(SETTLE_SEC + 5, lambda end=until: "q" if time.monotonic() > end else None)
            found = session.controllers[0].command()
            frequency = session.frequencies[0] + found.frequency_offset_hz
            phase = refer_to_clock(anti, frequency, found.amplitude, found.phase_rad)
            result = hold(mac, anti, phone, path, (frequency, found.amplitude, phase),
                          lambda line: print(line, flush=True))
            anti.set(0, frequency, 0.0)
            (folder / f"{tone}.json").write_text(json.dumps({
                "volume": args.volume, "heard_hz": session.frequencies[0], "played_hz": frequency,
                "amplitude": found.amplitude, "path_to_mic": abs(path), "settle": session.history, **result}))
    finally:
        anti.set(0, 100.0, 0.0)
        stream.stop()
        stream.close()
        player.play(None, 0)
        print("saved", folder, flush=True)


if __name__ == "__main__":
    main()
