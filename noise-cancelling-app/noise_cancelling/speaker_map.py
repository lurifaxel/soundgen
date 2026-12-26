"""What can the MacBook's speakers do from 80 to 1000 Hz? Start at `main`; simulations use `rolloff`.

Each speaker plays a sweep, then steady tones at rising levels up to the anti-tones' cap, at the volume ear mode
runs at. The MacBook's microphone and a phone propped where a head would be listen. Saved per speaker and pitch:
how loud it arrives at both, and where harmonics or compression begin (judged as in `speaker_floor`); from the
sweep, the impulse responses and the delay from playing to hearing. About 2 minutes, plays tones.

    python -m noise_cancelling.speaker_map       # web_phone.py running and the phone sending

    SPEAKER_MAP=runs/speaker_map/<time>.json python -m noise_cancelling.simulate_reference   # use it, not the
                                                                            # one kept in speaker_map_mac.json
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import sounddevice as sd

from noise_cancelling import speaker_floor as floor
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import STEADY_MIC, Phone
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, route_macos_output

RATE = floor.RATE
VOLUME = 70  # as ear mode
TONES_HZ = (80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000)  # thirds of an octave
LEVELS = (0.015, 0.03, 0.06)  # the last is the most an anti-tone may play
QUIET_SEC, STEP_SEC, LAG_SEC, FADE_SEC = 0.7, 1.0, 0.35, 0.05
SWEEP_HZ, SWEEP_SEC, SWEEP_LEVEL, GAP_SEC, IR_SEC = (60.0, 1500.0), 2.0, 0.03, 0.6, 0.3
EARLY_SEC = 1.5  # the phone records this much longer than the Mac plays: it starts when the word reaches it
SPEAKERS = ("left", "right")


def main(argv: list[str] | None = None, playrec: Callable[[np.ndarray], np.ndarray] | None = None,
         phone=None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=APP_ROOT / "runs" / "speaker_map")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    args = parser.parse_args(argv)
    if phone is None:
        phone = Phone(args.server_url, APP_ROOT, STEADY_MIC)
        phone.prepare()  # before the volume and any sound: no phone, no run
    playrec = playrec or _mac()
    began = time.monotonic()
    impulses, delays = sweeps(playrec, phone)
    print("delay from playing to the MacBook's microphone:",
          ", ".join(f"{name} {ms:.1f} ms" for name, ms in delays.items()), flush=True)
    rows = []
    for hz in TONES_HZ:
        for side, name in enumerate(SPEAKERS):
            rows.append(one_tone(playrec, phone, side, hz) | {"speaker": name})
            print(line(rows[-1]), flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    saved = args.out / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    saved.write_text(json.dumps({"volume": VOLUME, "rate": RATE, "delay_ms": delays, "tones": rows}, indent=1))
    np.savez_compressed(saved.with_suffix(".npz"), **impulses)
    print(f"saved in {saved} after {time.monotonic() - began:.0f} s")
    return saved


def _mac() -> Callable[[np.ndarray], np.ndarray]:
    if not route_macos_output()["ok"] or not ensure_macos_output_volume(VOLUME).get("ok"):
        raise SystemExit(f"could not set the Mac to its own speakers at volume {VOLUME}, so nothing was played")
    devices = (resolve_input_device("MacBook Pro Microphone"),
               resolve_output_device("MacBook Pro Speakers", role="test")[0])

    def playrec(out: np.ndarray) -> np.ndarray:
        heard = sd.playrec(out, samplerate=RATE, channels=1, device=devices, dtype="float32")
        sd.wait()
        return heard[:, 0].astype(float)

    return playrec


def both(playrec, phone, out: np.ndarray, label: str) -> tuple[np.ndarray, np.ndarray]:
    """Play `out` and give what the MacBook and the phone heard. The phone's start is not known."""
    got: list = []

    def record() -> None:
        try:
            got.append(phone.record(label, out.shape[0] / RATE + EARLY_SEC))
        except Exception as problem:  # noqa: BLE001  # raised again below, in the caller's thread
            got.append(problem)

    recording = threading.Thread(target=record, daemon=True)
    recording.start()
    time.sleep(0.5)
    mac = playrec(out)
    recording.join()
    if isinstance(got[0], Exception):
        raise got[0]
    audio, rate = got[0]
    if rate != RATE:
        raise SystemExit(f"the phone recorded at {rate} Hz, not {RATE}")
    return mac, np.asarray(audio, dtype=float)


def sweep() -> np.ndarray:
    """A logarithmic sweep, faded."""
    t = np.arange(int(SWEEP_SEC * RATE)) / RATE
    low, high = SWEEP_HZ
    k = np.log(high / low)
    wave = SWEEP_LEVEL * np.sin(2 * np.pi * low * SWEEP_SEC / k * np.expm1(t * k / SWEEP_SEC))
    ramp = np.minimum(1.0, np.minimum(t, t[::-1]) / FADE_SEC)
    return (wave * ramp).astype(np.float32)


def impulse(heard: np.ndarray, played: np.ndarray) -> np.ndarray:
    """What one sample at full level would sound like, within the swept pitches."""
    size = heard.size + played.size
    x, y = np.fft.rfft(played, size), np.fft.rfft(heard, size)
    f = np.fft.rfftfreq(size, 1.0 / RATE)
    inside = (f >= SWEEP_HZ[0] * 1.2) & (f <= SWEEP_HZ[1] / 1.2)
    response = np.where(inside, y * np.conj(x) / (np.abs(x) ** 2 + 1e-3 * np.max(np.abs(x) ** 2)), 0)
    return np.fft.irfft(response, size)


def sweeps(playrec, phone) -> tuple[dict, dict]:
    """The left speaker sweeps, then the right, in one recording, so their times at the phone compare."""
    wave = sweep()
    one, gap = wave.size, int(GAP_SEC * RATE)
    out = np.zeros((2 * (one + gap), 2), dtype=np.float32)
    out[:one, 0] = wave
    out[one + gap: 2 * one + gap, 1] = wave
    mac, at_phone = both(playrec, phone, out, "sweep")
    keep = int(IR_SEC * RATE)
    impulses, delays, start = {}, {}, None
    for side, name in enumerate(SPEAKERS):
        ir = impulse(mac, out[:, side])
        impulses[f"mac_{name}"] = ir[:keep].astype(np.float32)
        delays[name] = float(np.argmax(np.abs(ir[:keep])) / RATE * 1000.0)
        there = impulse(at_phone, out[:, side])
        if start is None:  # both phone responses are cut at the same place, a little before the left one peaks
            start = int(np.argmax(np.abs(there))) - int(0.01 * RATE)
        impulses[f"phone_{name}"] = np.take(there, np.arange(start, start + keep), mode="wrap").astype(np.float32)
    return impulses, delays


def block(side: int, hz: float) -> np.ndarray:
    """Silence, then each level in turn."""
    n = np.arange(int(STEP_SEC * RATE))
    ramp = np.minimum(1.0, np.minimum(n, n[::-1]) / (FADE_SEC * RATE))
    wave = np.concatenate([np.zeros(int(QUIET_SEC * RATE)),
                           *[level * ramp * np.sin(2 * np.pi * hz * n / RATE) for level in LEVELS]])
    out = np.zeros((wave.size, 2), dtype=np.float32)
    out[:, side] = wave
    return out


def parts(heard: np.ndarray, start: int) -> list[np.ndarray]:
    """The steady part of the silence and of each level, from where the block starts in `heard`."""
    quiet, step = int(QUIET_SEC * RATE), int(STEP_SEC * RATE)
    first = [heard[start + int(0.1 * RATE): start + quiet]]
    return first + [heard[start + quiet + i * step + int(LAG_SEC * RATE): start + quiet + (i + 1) * step
                          - int(FADE_SEC * RATE)] for i in range(len(LEVELS))]


def found_start(heard: np.ndarray, hz: float) -> int:
    """Where the block starts in the phone's recording: where the steps of its tone fit best."""
    hop = int(0.01 * RATE)
    turned = heard * np.exp(-2j * np.pi * hz * np.arange(heard.size) / RATE)
    env = np.abs(np.add.reduceat(turned, np.arange(0, turned.size - hop, hop))) / hop
    env = np.convolve(env, np.ones(5) / 5, mode="same")
    wanted = np.repeat((0.0, *LEVELS), [int(QUIET_SEC * 100), *[int(STEP_SEC * 100)] * len(LEVELS)])
    wanted = wanted - wanted.mean()
    fit = np.correlate(env, wanted, mode="valid")
    return int(np.argmax(fit)) * hop


def one_tone(playrec, phone, side: int, hz: float) -> dict:
    mac, at_phone = both(playrec, phone, block(side, hz), f"tone{hz:.0f}")
    start = min(found_start(at_phone, hz), at_phone.size - block(side, hz).shape[0])
    row: dict = {"hz": hz}
    for where, heard in (("mac", parts(mac, 0)), ("phone", parts(at_phone, max(0, start)))):
        sizes = [np.array([abs(demodulate(part, RATE, hz * k, 0)) for k in (1, *floor.HARMONICS)]) for part in heard]
        steps: list[dict] = []
        for level, now in zip(LEVELS, sizes[1:], strict=True):
            steps.append(floor.judge(level, now, sizes[0], steps))
        clean = [s["level"] for s in steps if s["verdict"] == "clean"]
        best = [s for s in steps if s["verdict"] == "clean"] or steps[:1]
        row[where] = {"per_unit": best[-1]["heard"] / best[-1]["level"], "clean_up_to": max(clean, default=None),
                      "steps": steps}
    return row


def line(row: dict) -> str:
    said = []
    for where in ("mac", "phone"):
        worst = row[where]["steps"][-1]
        said.append(f"{where} {20 * np.log10(row[where]['per_unit'] + 1e-12):6.1f} dB, "
                    f"clean to {row[where]['clean_up_to'] or 'none'}, {worst['over_room']:.0f}x the room")
    return f"{row['speaker']:>5} {row['hz']:>4} Hz: " + "; ".join(said)


MEASURED = Path(__file__).with_name("speaker_map_mac.json")  # axel's Mac, for the simulations


def rolloff(path: str | Path, frequencies: np.ndarray, where: str = "mac") -> np.ndarray:
    """The measured size of the speakers' response at each frequency, 1 where they are at their loudest.

    For the simulations, in place of a guessed high-pass. Both speakers together; straight lines between the
    measured pitches; below the lowest it falls 24 dB an octave, above the highest it stays.
    """
    rows = json.loads(Path(path).read_text())["tones"]
    hz = np.array(sorted({row["hz"] for row in rows}), dtype=float)
    size = np.array([np.mean([row[where]["per_unit"] for row in rows if row["hz"] == f]) for f in hz])
    size = size / size.max()
    f = np.maximum(np.asarray(frequencies, dtype=float), 1.0)
    found = np.exp(np.interp(np.log(f), np.log(hz), np.log(size)))
    return np.where(f < hz[0], size[0] * (f / hz[0]) ** 4, found)


if __name__ == "__main__":
    main()
