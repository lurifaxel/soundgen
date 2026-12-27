"""Quiet a noise at both ears by predicting it from the MacBook microphone. Start at `session`.

The phone is held at each ear once while the speakers play sweeps; then it can be put away. The MacBook listens,
and plays what `solve/predict.py` works out, refitted to the noise every couple of seconds. Unlike
`live_cancel.py --ears` it does not follow tones, so it can take more of a noise that is not quite steady.
Tried in simulation only. Each run keeps its recordings in `runs/predict/<time>/`.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy import signal

from noise_cancelling.live_ears_raw import record_sound
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import STEADY_MIC, Phone
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.keys import TOGGLE, single_keys
from noise_cancelling.play.predict_stream import PredictStream
from noise_cancelling.solve import predict, predict_calibrate
from noise_cancelling.testbed.mac_audio import (
    ensure_macos_output_volume,
    get_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

RATE = predict.RATE
REFIT_SEC, FIT_SEC = 2.0, 12.0
PHONE_LEAD_SEC, PHONE_TAIL_SEC = 0.7, 2.0
CHECK_SEC, CHECK_ROUNDS, CHECK_SKIP_SEC = 4.0, 3, 1.2
VOLUME_EVERY_SEC = 10.0  # asking for the Mac's volume starts a program
SWITCH_SEC = 0.0005  # how long one thread may keep another waiting: the sound must not wait


def session(stream: PredictStream, phone, folder: Path, ask: Callable[[str], object],
            read: Callable[[], str | None], seconds: float, caution: float,
            wait: Callable[[float], None] = time.sleep, say: Callable[[str], None] = print) -> dict:
    """Calibrate at both ears, then cancel until q: space switches, c checks at an ear."""
    paths, noise = calibrate(stream, phone, folder, ask, wait, say)
    stream.canceller.mac = paths.mac
    filters, expected = predict.design(noise, paths, caution)
    report: dict = {"promised_db": predict.promised(noise, paths, filters), "checks": [], "stops": []}
    say("If the measured paths hold: {:.1f} dB quieter at the left ear, {:.1f} dB at the right."
        .format(*report["promised_db"]))
    if min(report["promised_db"]) < 1:
        say("That is next to nothing: the noise cannot be predicted well, or the phone's recording did not fit.")
    ask("Put the phone down, sit as before and press Enter to start cancelling.")
    cancel(stream, phone, folder, ask, read, seconds, Refit(stream, paths, noise, caution), (filters, expected),
           report, wait, say)
    return report


def cancel(stream: PredictStream, phone, folder: Path, ask, read, seconds: float, fit: Refit, first: tuple,
           report: dict, wait, say) -> None:
    """Play the anti-noise until q or `seconds`, refitting it, and add what happened to `report`."""
    say("Space: anti-noise off and on. c: check at an ear with the phone. q: stop.")
    stream.canceller.use(*first)
    stream.canceller.switch(True)
    began = fitted = stream.count
    told = ""
    while stream.count - began < seconds * RATE:
        wait(0.1)
        key = read()
        if key == "q":
            break
        if key == TOGGLE:
            told = ""
            switch(stream, fit, *first)
            say("anti-noise ON" if stream.canceller.on else "anti-noise off")
        if key == "c" and not stream.stalls:
            report["checks"].append(check(stream, phone, folder, fit, ask, wait, say))
        told = _say_stop(stream, told, (stream.count - began) / RATE, report, say)
        if stream.count - fitted >= REFIT_SEC * RATE:
            fitted = stream.count
            fit()
    stream.canceller.switch(False)


def _say_stop(stream: PredictStream, told: str, at_sec: float, report: dict, say) -> str:
    """Say once why the anti-noise stopped itself, if it did. Returns what has been told."""
    why = stream.canceller.tripped
    if not why or why == told:
        return told
    say(f"The anti-noise is off: {why}. {'Type q and run again.' if stream.stalls else 'Space tries again.'}")
    report["stops"].append({"at_sec": at_sec, "why": why})
    return why


def switch(stream: PredictStream, fit: Refit, filters: np.ndarray, expected: float) -> None:
    """Off and on, or back on after it stopped itself: with the first filters, fitted before anything ran away."""
    if stream.canceller.tripped:
        stream.canceller.use(filters, expected)
        fit.forget()
        stream.canceller.switch(True)
    else:
        stream.canceller.switch(not stream.canceller.on)


class Refit:
    """Fit the filters to the noise as it has been lately."""

    def __init__(self, stream: PredictStream, paths: predict.Paths, noise: np.ndarray, caution: float) -> None:
        self.stream, self.paths, self.first, self.caution = stream, paths, noise, caution
        self.since = stream.count

    def forget(self) -> None:
        """What was heard up to now may hold a runaway of our own."""
        self.since = self.stream.count

    def __call__(self) -> None:
        if self.stream.canceller.tripped:
            self.forget()
            return
        new = min(self.stream.count - self.since, int(FIT_SEC * RATE))
        heard = self.stream.noise[self.stream.noise.size - new :]
        x = np.concatenate([self.first, heard])[-int(FIT_SEC * RATE) :]
        self.stream.canceller.use(*predict.design(x, self.paths, self.caution))


def calibrate(stream: PredictStream, phone, folder: Path, ask, wait, say) -> tuple[predict.Paths, np.ndarray]:
    how = predict_calibrate.plan()
    length = how.sound.shape[0] / RATE
    takes = []
    for side in ("LEFT", "RIGHT"):
        ask(f"Keep the noise on. Hold the phone at your {side} ear, keep still and press Enter "
            f"({length:.0f} s: a sweep from each speaker, a pause, a sweep).")
        phone_sound = _while_recording(phone, length + PHONE_LEAD_SEC + PHONE_TAIL_SEC, wait,
                                       lambda: _play(stream, how.sound, wait))
        mac = stream.recorded(how.sound.shape[0])
        if stream.stalls:
            raise SystemExit("the sound stalled during the measurement. Run it again.")
        np.savez_compressed(folder / f"take-{side.lower()}.npz", mac=mac, phone=phone_sound)
        takes.append((mac, phone_sound))
        say(f"{side.lower()} ear measured")
    say("working it out...")
    paths, noise = predict_calibrate.paths_from(how, takes)
    np.savez_compressed(folder / "paths.npz", noise=paths.noise, ears=paths.ears, mac=paths.mac, heard=noise)
    return paths, noise


def check(stream: PredictStream, phone, folder: Path, fit: Refit, ask, wait, say) -> dict:
    """How much quieter the phone hears it, held at an ear, the anti-noise on against off."""
    stream.canceller.switch(False)
    ask("Hold the phone at one ear, keep still and press Enter (25 s, the anti-noise goes on and off).")
    length = 2 * CHECK_ROUNDS * CHECK_SEC

    def switching() -> None:
        for turn in range(2 * CHECK_ROUNDS):
            stream.canceller.switch(turn % 2 == 0)
            for _ in range(int(CHECK_SEC / 2)):
                wait(2.0)
                if turn % 2 == 0:
                    fit()

    sound = _while_recording(phone, length + PHONE_LEAD_SEC + 1.0, wait, switching)
    stream.canceller.switch(True)
    np.savez_compressed(folder / f"check-{time.strftime('%H%M%S')}.npz", phone=sound)
    gain = on_off_db(sound)
    stopped = f" (it stopped itself: {stream.canceller.tripped})" if stream.canceller.tripped else ""
    say(f"at that ear: {gain:.1f} dB quieter with the anti-noise on{stopped}. Put the phone down.")
    return {"db": gain}


def on_off_db(sound: np.ndarray) -> float:
    """From a recording at `RATE` in which the anti-noise was on and off in turns of `CHECK_SEC`."""
    heard = signal.sosfilt(predict.AS_HEARD, sound)
    power: list[list[float]] = [[], []]
    for turn in range(2 * CHECK_ROUNDS):
        start = int((PHONE_LEAD_SEC + turn * CHECK_SEC + CHECK_SKIP_SEC) * RATE)
        piece = heard[start : start + int((CHECK_SEC - CHECK_SKIP_SEC - 0.3) * RATE)]
        power[turn % 2].append(float(np.mean(piece**2)))
    on, off = (float(np.median(p)) for p in power)
    return float(10 * np.log10(off / max(on, 1e-30)))


def _play(stream: PredictStream, sound: np.ndarray, wait) -> None:
    stream.play(sound)
    while stream.playing:
        wait(0.1)


def _while_recording(phone, seconds: float, wait, act: Callable[[], None]) -> np.ndarray:
    """Do `act` while the phone records, and give its recording at `RATE`."""
    got: list = []
    recording = threading.Thread(target=lambda: got.append(record_sound(phone, seconds)), daemon=True)
    recording.start()
    wait(PHONE_LEAD_SEC)
    act()
    recording.join(seconds + 40)
    if not got or isinstance(got[0], Exception):
        raise SystemExit(f"the phone did not record: {got[0] if got else 'nothing came'}")
    audio, rate = got[0]
    return signal.resample_poly(np.asarray(audio, dtype=float), RATE, int(rate))


def _watching_volume(canceller: predict.Canceller) -> Callable[[float], None]:
    """Sleep, and mute if the Mac's volume is changed: the paths were measured at this one."""
    volume = get_macos_output_volume().get("volume")
    asked = time.monotonic()

    def wait(seconds: float) -> None:
        nonlocal asked
        time.sleep(seconds)
        if volume is None or time.monotonic() - asked < VOLUME_EVERY_SEC:
            return
        asked = time.monotonic()
        now = get_macos_output_volume().get("volume")
        if now is not None and abs(now - volume) > 1:
            canceller.tripped = "the Mac's volume changed"

    return wait


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=70, choices=range(0, 76), metavar="0-75")
    parser.add_argument("--seconds", type=float, default=600.0)
    parser.add_argument("--caution", type=float, default=predict.CAUTION,
                        help="higher is safer against stopping itself and quiets less; try 0.5 if it keeps stopping")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT)
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)
    folder = APP_ROOT / "runs" / "predict" / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    print("This records sound, which may hold speech. It stays in", folder, flush=True)
    sys.setswitchinterval(SWITCH_SEC)
    canceller = predict.Canceller(np.zeros((2, predict.PATH)))
    stream = PredictStream(canceller)
    sound = stream.open(resolve_input_device(args.microphone),
                        resolve_output_device(args.speakers, role="anti")[0])
    phone = Phone(args.server_url, args.server_root, STEADY_MIC)
    report: dict = {"volume": args.volume, "caution": args.caution}
    wait = _watching_volume(canceller)

    try:
        sound.start()
        phone.prepare()
        with single_keys() as read:
            def ask(words: str) -> None:
                print(words, flush=True)
                while (key := read()) != "":
                    if key == "q":
                        raise KeyboardInterrupt
                    time.sleep(0.05)

            report.update(session(stream, phone, folder, ask, read, args.seconds, args.caution, wait))
    except KeyboardInterrupt:
        pass
    finally:
        canceller.switch(False)
        report["stalls"] = stream.stalls
        (folder / "report.json").write_text(json.dumps(report, indent=2))
        print("saved", folder / "report.json", flush=True)
        time.sleep(0.2)
        sound.stop()
        sound.close()
