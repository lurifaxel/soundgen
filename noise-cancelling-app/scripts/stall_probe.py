#!/usr/bin/env python3
"""Why does the sound stall? Opens the app's stream, plays silence, and watches its timestamps. Silent unless --tone.

    python scripts/stall_probe.py                # about 3 minutes on this Mac
    python scripts/stall_probe.py --tone 173       # 2 minutes with a soft tone, idle and then busy as a follower is

Four ways, 45 s each: the small (default) and the large sound buffer, each with the devices left as they are and
with them set to 48 kHz (which stays set). For each: the stalls the app would count, how far the input and output
stamps jumped, whether the delay between them changed for good, whether the system said it lost sound, and
whether samples went missing against the clock. A line each, also saved in `runs/stall-probe/<time>.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.always_on.buffers import LARGE_BLOCK, LARGE_LATENCY_SEC  # noqa: E402
from noise_cancelling.listen.readings import demodulate  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.mac_audio import DROPPED, SAMPLE_RATE, STAMPS, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.testbed.mac_audio import lower_output_volume  # noqa: E402

PEAK, VOLUME = 0.02, 70  # the soft tone, of full scale, and the most the Mac's volume may be while it plays

WAYS = (("small buffer", False, False), ("large buffer", True, False),
        ("small buffer, devices at 48 kHz", False, True), ("large buffer, devices at 48 kHz", True, True))
WITH_TONE = (("small buffer, tone", False, False), ("large buffer, tone", True, False),
             ("small buffer, tone, busy", False, False), ("large buffer, tone, busy", True, False))


class Watch(MacAudio):
    """`MacAudio` that also keeps every block's arrival, size, stamps and lost-sound flags."""

    def __init__(self) -> None:
        super().__init__(ToneSet(SAMPLE_RATE, 1))  # nothing set: silence
        self.rows: list[tuple] = []
        self.sound: list[np.ndarray] = []
        self.stalled_at: list[int] = []  # the sample each counted stall was noticed at

    def __call__(self, indata, outdata, frames, _time, status) -> None:
        lost = any(getattr(status, name, False) for name in DROPPED)
        self.rows.append((time.monotonic(), frames, *(getattr(_time, name, 0.0) for name in STAMPS), lost))
        self.sound.append(indata[:, 0].copy())
        at, slips = self.heard_samples, self.slips
        super().__call__(indata, outdata, frames, _time, status)
        if self.slips > slips:
            self.stalled_at.append(at)


def phase_steps(sound: np.ndarray, hz: float, stalled_at: list[int]) -> list[float]:
    """For each stall, how many degrees the heard tone's phase moved across it. A real one moves it."""
    wide, clear = SAMPLE_RATE // 2, SAMPLE_RATE // 5  # half a second each side, well clear of the stall
    steps = []
    for at in stalled_at:
        if at - clear - wide < 0 or at + clear + wide > sound.size:
            continue
        before, after = (demodulate(sound[start : start + wide], SAMPLE_RATE, hz, start)
                         for start in (at - clear - wide, at + clear))
        steps.append(round(float(np.degrees(np.angle(after / before))), 1))
    return steps


def findings(rows: list[tuple], slips: int) -> dict:
    """What the blocks of one stream say, leaving out its first second."""
    at, frames, heard, played, lost = (np.array(column, dtype=float) for column in zip(*rows, strict=True))
    before = np.concatenate([[0.0], np.cumsum(frames)[:-1]]) / SAMPLE_RATE  # each block's place in samples
    on = before >= 1.0
    at, before, heard, played, lost = at[on], before[on], heard[on], played[on], lost[on]
    edge = max(len(at) // 10, 1)

    def moved(x: np.ndarray) -> float:  # ms, last tenth against first tenth
        return round(float(1000 * (np.median(x[-edge:]) - np.median(x[:edge]))), 1)

    def jump(x: np.ndarray) -> float:  # ms, largest step between neighbouring blocks
        return round(float(1000 * np.abs(np.diff(x)).max()), 1)

    return {"stalls": slips, "input_jump_ms": jump(heard - before), "output_jump_ms": jump(played - before),
            "input_moved_ms": moved(heard - before), "output_moved_ms": moved(played - before),
            "delay_changed_ms": moved(played - heard), "blocks_with_lost_sound": int(lost.sum()),
            "behind_the_clock_ms": moved(at - before), "block_sizes": sorted({int(f) for f in frames[on]})}


def work(watch: MacAudio, seconds: float) -> None:
    """Keep the main thread as busy as following a hum does: every 0.1 s, readings and some plain Python."""
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        began = time.monotonic()
        for hz in range(90, 160, 5):
            watch.tone(hz, 1.0)
        sum(i * i for i in range(200_000))  # holds Python's lock, as the followers' own logic does
        time.sleep(max(0.0, 0.1 - (time.monotonic() - began)))


def main() -> None:
    import sounddevice as sd

    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, help="for each of the four ways: 45, or 30 with a tone")
    parser.add_argument("--tone", type=float, default=0.0, metavar="HZ", help="play a soft tone while watching")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    args = parser.parse_args()
    seconds = args.seconds or (30.0 if args.tone else 45.0)
    if args.tone:
        lower_output_volume(VOLUME)
    devices = resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0]

    def rates() -> str:
        return ", ".join(f"{sd.query_devices(d)['name']}: {sd.query_devices(d)['default_samplerate']:.0f} Hz"
                         for d in devices)

    print(f"as the Mac is: {rates()}", flush=True)
    found = {"before": rates()}
    for name, large, set_rate in WITH_TONE if args.tone else WAYS:
        watch = Watch()
        if args.tone:
            watch.player.set(0, args.tone, PEAK)
        more = {"blocksize": LARGE_BLOCK, "latency": LARGE_LATENCY_SEC} if large else {}
        if set_rate:
            more["extra_settings"] = sd.CoreAudioSettings(change_device_parameters=True)
        with sd.Stream(device=devices, channels=(1, 2), samplerate=SAMPLE_RATE, dtype="float32",
                       callback=watch, **more):
            if name.endswith("busy"):
                time.sleep(2.0)  # so there is something to read
                work(watch, seconds - 2.0)
            else:
                time.sleep(seconds)
        found[name] = findings(watch.rows, watch.slips) | {"rates": rates()}
        if args.tone:
            sound = np.concatenate(watch.sound)
            found[name]["phase_step_deg"] = phase_steps(sound, args.tone, watch.stalled_at)
            kept = APP_ROOT / "runs" / "stall-probe" / f"{time.strftime('%Y%m%d-%H%M%S')}"
            kept.parent.mkdir(parents=True, exist_ok=True)
            wavfile.write(f"{kept}.wav", SAMPLE_RATE, sound.astype(np.float32))
            np.save(f"{kept}-blocks.npy", np.array(watch.rows))
        print(f"{name}: {found[name]}", flush=True)
    out = APP_ROOT / "runs" / "stall-probe" / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(found, indent=2))
    print(f"saved {out}")


if __name__ == "__main__":
    main()
