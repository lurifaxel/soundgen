"""Quiet a noise at both ears by predicting it from the MacBook microphone. Start at `session`.

One command: it starts the phone's page, waits for a steady hum, and the phone is held at each ear once while the
speakers play soft sweeps; then it can be put away. The MacBook listens,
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

from noise_cancelling.listen import hum_check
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
from noise_cancelling.user_mode import phone_page

RATE = predict.RATE
STALLED = "the Mac's sound stalled, which shifts what was measured, so both ears again"
REFIT_SEC, FIT_SEC = 2.0, 12.0
PHONE_LEAD_SEC, PHONE_TAIL_SEC = 0.7, 1.5
STEADY_SEC = 4.0  # listened to for a hum before measuring
STOPPED_SHARE = 0.5  # of the level before a measurement: less in its quiet part means the noise stopped
CHECK_SEC, CHECK_ROUNDS, CHECK_SKIP_SEC = 4.0, 3, 1.2
VOLUME_EVERY_SEC = 10.0  # asking for the Mac's volume starts a program
SWITCH_SEC = 0.0005  # how long one thread may keep another waiting: the sound must not wait


class PhoneFailed(RuntimeError):
    pass


def session(stream: PredictStream, phone, folder: Path, ask: Callable[[str], object],
            read: Callable[[], str | None], seconds: float, caution: float,
            wait: Callable[[float], None] = time.sleep, say: Callable[[str], None] = print) -> dict:
    """Calibrate at both ears, then cancel until q: space switches, c checks at an ear."""
    paths, noise = calibrate(stream, phone, folder, ask, read, wait, say)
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


def calibrate(stream: PredictStream, phone, folder: Path, ask, read, wait, say) -> tuple[predict.Paths, np.ndarray]:
    how = predict_calibrate.plan()
    wait_for_hum(stream, read, wait, say)
    takes: list = []
    while len(takes) < 2:
        side = ("LEFT", "RIGHT")[len(takes)]
        ask(f"Keep the noise on. Hold the phone at your {side} ear, keep still and press Enter "
            f"({how.sound.shape[0] / RATE:.0f} s: a soft rising sweep from each speaker, a pause, a sweep).")
        wait_for_hum(stream, read, wait, say)  # a fridge may have stopped since
        take = _take(stream, phone, how, wait)
        again = take if isinstance(take, str) else _spoiled(stream, how, take)
        if again == STALLED:
            takes = []
        if again:
            say(f"Once more: {again}.")
            continue
        mac, phone_sound = take[:2]
        np.savez_compressed(folder / f"take-{side.lower()}.npz", mac=mac, phone=phone_sound)
        takes.append((mac, phone_sound))
        say(f"{side.lower()} ear measured")
    say("working it out...")
    paths, noise = predict_calibrate.paths_from(how, takes)
    np.savez_compressed(folder / "paths.npz", noise=paths.noise, ears=paths.ears, mac=paths.mac, heard=noise)
    return paths, noise


def _spoiled(stream: PredictStream, how: predict_calibrate.Plan, take: tuple) -> str:
    """Why a measurement cannot be used, or ""."""
    mac, _, stalls, before = take
    if stream.stalls > stalls:
        return STALLED
    return "the noise stopped while measuring" if _level(mac[how.noise]) < STOPPED_SHARE * before else ""


def _take(stream: PredictStream, phone, how: predict_calibrate.Plan, wait) -> tuple | str:
    """One ear: what the microphone and the phone recorded, the stalls before it and how loud the noise was. Or
    why there is nothing."""
    stalls, before = stream.stalls, _level(stream.noise[-int(STEADY_SEC * RATE) :])
    length = how.sound.shape[0] / RATE
    try:
        sound = _while_recording(phone, length + PHONE_LEAD_SEC + PHONE_TAIL_SEC, wait,
                                 lambda: _play(stream, how.sound, wait))
    except PhoneFailed as problem:
        return f"the phone did not record ({problem}). See that its page is open and the microphone on"
    return stream.recorded(how.sound.shape[0]), sound, stalls, before


def _level(sound: np.ndarray) -> float:
    return float(np.std(signal.sosfilt(predict.BAND, sound)))


def wait_for_hum(stream: PredictStream, read, wait, say) -> None:
    """Return once the microphone hears a tone that holds its pitch and level, or Enter is pressed."""
    told = False
    while True:
        if stream.count - stream.quiet_since >= STEADY_SEC * RATE:  # all of it heard since the sweeps
            if _steady(stream.noise[-int(STEADY_SEC * RATE) :]):
                return
            if not told:
                say("Waiting for a steady hum. Turn the noise on (Enter starts without one, q stops).")
                told = True
        wait(0.5)
        key = read()
        if key == "":
            return
        if key == "q":
            raise KeyboardInterrupt


def _steady(sound: np.ndarray) -> bool:
    try:
        return any(tone.steady for tone in hum_check.check(sound, RATE).tones)
    except ValueError:  # silence
        return False


def connect_phone(url: str, log: Path, read, say=print) -> None:
    """Start the phone's page if no server runs, and wait until the phone is sending."""
    server = phone_page.start_server(log, url)
    phone_page.wait_for_server(url)
    time.sleep(1.0)  # one that replaces another server needs a moment
    told = False
    while not phone_page.phone_ready(url):
        if not told:
            address = phone_page.address()
            say(f"\nOn the phone, on the same Wi-Fi, open:\n\n    {address}\n\nthen tap Start the microphone.")
            _show_code(address, say)
            told = True
        if server.poll() not in (None, 0):
            raise SystemExit(f"the server for the phone stopped. See {log}")
        time.sleep(0.5)
        if read() == "q":
            raise KeyboardInterrupt


def _show_code(address: str, say) -> None:
    try:
        import segno
    except ImportError:
        say("For a code to scan instead: pip install segno")
        return
    segno.make(address, error="l").terminal(compact=True)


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

    try:
        sound = _while_recording(phone, length + PHONE_LEAD_SEC + 1.0, wait, switching)
    except PhoneFailed as problem:
        say(f"no figure: the phone did not record ({problem}).")
        return {"failed": str(problem)}
    finally:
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
        raise PhoneFailed(got[0] if got else "nothing came")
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
        with single_keys() as read:
            connect_phone(args.server_url, APP_ROOT / "runs" / "web_phone" / "server.log", read)
            sound.start()
            phone.prepare()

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
