"""Quiet steady tones at both ears. Start reading at `cancel_at_ears`.

The phone is held at each ear once while the noise plays. After that the MacBook microphone
follows the noise and the phone can be put away. See docs/adrs/0007-aim-with-the-mac-microphone.md.
On hardware, tried only with a tone the Mac played itself.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from noise_cancelling.ear_rig import SETTLE_SEC, Rig
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import STEADY_MIC, Phone
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.ear_aim import (
    EarResponse,
    Readings,
    Reference,
    aim,
    clock_drift,
    level_spread,
    measure_ear,
    measure_reference,
    only,
    reference_turns,
    turns,
)
from noise_cancelling.solve.ear_follow import RIPPLE, EarFollower
from noise_cancelling.solve.spill import spill_shares
from noise_cancelling.testbed.mac_audio import lower_output_volume

# The MacBook hears its own speakers at once, so it switches and corrects quickly. A short wait
# lets a changed test tone's echoes settle; a correction changes the sound only a little.
REFERENCE_SETTLE_SEC = 0.3
FOLLOW_SETTLE_SEC = 0.3  # covers a sound round trip of up to about a quarter second
FOLLOW_WINDOW_SEC = 0.3
SLIPPED = "the sound stalled, so the speaker paths measured earlier no longer hold"
FOLLOW_LATE_SEC = 0.1  # the end of that window, to see how fast the noise turns within it
LATE_APART_HZ = 25.0  # tones closer than this run into each other in so short a window
MAX_MISFIT = 0.3  # clean simulated readings stay under this nine times in ten
MAX_LEVELLING = 0.4  # share of a level change undone by the phone's gain
LEVELLED = ("the test tones are answered differently depending on their level: the phone's microphone may be "
            "changing its gain, or the speakers distorting")
LEVELLED_TRIES = 3
MAX_LEVEL_SPREAD = 0.1  # simulated: one source stays under it, and most second sources a tenth as strong do not
MAX_CHECK_READINGS = 10  # more readings than planned, so as not to end halfway through a check
MAX_PHONE_TONES = 8  # as many as the phone app reports
SPILL_WINDOW_SEC = 0.6
MAX_SPILL = 0.2  # of a tone's noise, added to it by the other tones' anti-tones
SPILL_HALVINGS = 2  # times the anti-tones are turned down before giving up


def cancel_at_ears(args, rig, report: dict, ask: Callable[[str], object] = input) -> None:
    frequencies = rig.find_tones(args.listen_sec, args.max_tones)
    report["frequencies_hz"] = frequencies
    print("the MacBook hears", ", ".join(f"{f:.2f} Hz" for f in frequencies), flush=True)
    ask("Sit as you will sit, keep still and press Enter: the speakers play two short sets of test tones.")
    references = learn_speakers(args, rig, len(frequencies))
    references = tune_in(rig, references)

    ears = [hold_at(args, rig, references, side, ask) for side in ("LEFT", "RIGHT")]
    warn_if_unsteady(frequencies, ears, report)

    ask("Put the phone down, sit as before and press Enter to start cancelling.")
    followers = start_following(args, rig, references, list(zip(*ears, strict=True)))
    report["spill"] = back_off_if_distorting(rig, followers)
    follow(rig, followers, args.hold_sec)
    if not args.no_check:
        report["ears"] = []
        for side in ("left", "right"):
            if not followers[0].lost:
                report["ears"].append(check_ear(rig, followers, side, ask))
        follow(rig, followers, args.hold_sec)
    report["lost"] = followers[0].lost


def speaker_count(rig) -> int:
    """The MacBook's two, or three with `extra_speaker.py`."""
    return getattr(rig, "speakers", 2)


def learn_speakers(args, rig, tones: int, turns: tuple = ()) -> list[Reference]:
    """How the MacBook microphone hears each speaker, at each tone."""
    silent = only(-1, speaker_count(rig))
    times, heard, commands = [], [], []
    for turn in turns or reference_turns(speaker_count(rig)):
        command = _probe(args, turn, tones)
        rig.play(command)
        rig.sleep(REFERENCE_SETTLE_SEC + args.window_sec)
        phasors, at = rig.mac_tones(args.window_sec)
        times.append(at)
        heard.append(phasors)
        commands.append(command)
    rig.play(_probe(args, silent, tones))
    heard, commands = np.array(heard), np.array(commands)  # turn, tone (, speaker)
    return [measure_reference(Readings(np.array(times), heard[:, i], commands[:, i])) for i in range(tones)]


def hold_at(args, rig, references: list[Reference], side: str, ask: Callable[[str], object]) -> list[EarResponse]:
    """Measure one ear, and offer to do it again if the readings do not agree with each other.

    Unsteady readings can be kept. Readings that show a changing gain cannot: cancelling with
    them can make the ears louder.
    """
    ask(f"Hold the phone at your {side} ear, microphone by the ear, and press Enter.")
    levelled = 0
    while True:
        responses = learn_ear(args, rig, references)
        worst = max(response.misfit for response in responses)
        if max(response.levelling for response in responses) > MAX_LEVELLING:
            levelled += 1
            print(f"at the {side} ear, {LEVELLED}", flush=True)
            if levelled >= LEVELLED_TRIES:
                raise SystemExit(f"stopping: {LEVELLED}. Nothing was cancelled.")
            ask("Hold still in a quiet moment and press Enter to measure again.")
        elif worst <= MAX_MISFIT:
            return responses
        else:
            print(f"the {side} ear readings are unsteady ({worst:.0%} unexplained)", flush=True)
            if ask("Hold still in a quiet moment and press Enter to measure again, or type k to keep them.") == "k":
                return responses


def warn_if_unsteady(frequencies: list[float], ears: list[list[EarResponse]], report: dict) -> None:
    """Say which tones did not hold their level, which one steady source would."""
    spreads = [level_spread(list(tone)) for tone in zip(*ears, strict=True)]
    report["level_spread"] = spreads
    for frequency, spread in zip(frequencies, spreads, strict=False):
        if spread > MAX_LEVEL_SPREAD:
            print(f"the noise at {frequency:.0f} Hz rose and fell by {spread:.0%} while calibrating: it changed, "
                  "or a second source has the same tone. Expect less at the ears.", flush=True)


def tune_in(rig, references: list[Reference]) -> list[Reference]:
    """Work at the frequencies the noise really has from here on.

    A phone reading and the Mac reading paired with it are not taken at quite the same time.
    A tone that stands still against the Mac does not mind.
    """
    rig.retune([reference.drift for reference in references])
    return [replace(reference, drift=0.0) for reference in references]


def learn_ear(args, rig, references: list[Reference], rates: list[float] | None = None) -> list[EarResponse]:
    """How the noise and each speaker sound at the ear the phone is held at, at each tone.

    `rates` is how fast the phone's clock turns against the Mac's, if already known.
    """
    tones = len(references)
    times, at_phone, at_mac, commands = [], [], [], []
    for turn in turns(speaker_count(rig)):
        command = _probe(args, turn, tones)
        rig.play(command)
        rig.sleep(SETTLE_SEC)
        phasors, at, seconds = rig.phone_tones()
        times.append(at)
        at_phone.append(phasors)
        at_mac.append(rig.mac_tones(seconds)[0])  # the same moment, on the Mac
        commands.append(command)
    rig.play(_probe(args, only(-1, speaker_count(rig)), tones))
    at_phone, at_mac, commands = np.array(at_phone), np.array(at_mac), np.array(commands)
    heard = [Readings(np.array(times), at_phone[:, i], commands[:, i]) for i in range(tones)]
    clocks = rates or _clock_drifts(rig, heard, at_mac, references)
    return [measure_ear(one, at_mac[:, i], reference, clocks[i])
            for i, (one, reference) in enumerate(zip(heard, references, strict=True))]


def _clock_drifts(rig, heard: list[Readings], at_mac: np.ndarray, references: list[Reference]) -> list[float | None]:
    """The drift between the clocks at each tone, from the loudest one: it grows with the pitch.

    A faint tone gives a poor estimate by itself, which looks like an unsteady ear.
    """
    frequencies = list(getattr(rig, "frequencies", []))
    if len(heard) < 2 or len(frequencies) != len(heard):
        return [None] * len(heard)
    best = int(np.argmax([np.median(np.abs(at_mac[:, i])) for i in range(len(heard))]))
    drift = clock_drift(heard[best], at_mac[:, best], references[best])
    return [drift * frequency / frequencies[best] for frequency in frequencies]


def start_following(args, rig, references: list[Reference], tones: list,
                    kind: type[EarFollower] = EarFollower) -> list[EarFollower]:
    """One follower per tone. `tones` holds each tone's two ear responses."""
    rig.sleep(FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC)
    noise, _ = rig.mac_tones(FOLLOW_WINDOW_SEC)
    limit = args.max_anti_amplitude
    return [kind(reference, aim(list(ears), level, limit, kind.caution), limit)
            for reference, ears, level in zip(references, tones, noise, strict=True)]


def back_off_if_distorting(rig, followers: list[EarFollower]) -> list[float]:
    """Lower the speaker cap until the anti-tones no longer spill from one tone onto another.

    Plays for a few seconds at the levels cancelling will use. Returns the worst share found at
    each level tried, and stops the run if even the lowest one spills.
    """
    if len(followers) < 2:
        return []
    hush(rig, followers)
    noise = np.abs(_heard_after_settling(rig))
    wanted = np.array([f.aim * level for f, level in zip(followers, noise, strict=True)])
    limits = np.array([f.limit for f in followers])[:, None]
    drifts = np.array([f.drift for f in followers])
    peak = float(np.abs(_clipped(wanted, limits)).max())
    worst = []
    for halving in range(SPILL_HALVINGS + 1):
        # What is measured is what a follower with this cap plays, so tones already below it keep their level.
        caps = np.minimum(limits, peak * 0.5**halving * (1.0 + RIPPLE)) if halving else limits
        commands = _clipped(wanted, caps)
        spill = _measure_spill(rig, commands, drifts)
        if spill.max() > MAX_SPILL:  # once more, as a noise that changed looks the same
            spill = np.minimum(spill, _measure_spill(rig, commands, drifts))
        worst.append(float(spill.max()))
        if spill.max() <= MAX_SPILL:
            if halving:
                for follower, cap in zip(followers, caps[:, 0], strict=True):
                    follower.limit = float(cap)
                print(f"the speakers distort at full level: anti-tones kept below {caps.max():.3f}", flush=True)
            return worst
    raise SystemExit(f"stopping: the anti-tones spill {worst[-1]:.0%} of a tone's noise onto it even turned down. "
                     "The speakers distort, or the noise is changing. Nothing was cancelled.")


def _clipped(wanted: np.ndarray, limits: np.ndarray) -> np.ndarray:
    """`wanted` as followers with these caps play it: each speaker held below the cap, less the ripple."""
    return wanted * np.minimum(1.0, limits / (1.0 + RIPPLE) / np.maximum(np.abs(wanted), 1e-12))


def _measure_spill(rig, commands: np.ndarray, drifts: np.ndarray) -> np.ndarray:
    """For each tone, what the other tones' anti-tones add to it."""
    silence = np.zeros_like(commands)
    found = []
    before = _heard_after_settling(rig)
    for tone in range(len(commands)):
        others = commands.copy()
        others[tone] = 0.0
        rig.play(others, drifts)
        during = _heard_after_settling(rig)
        rig.play(silence, drifts)
        after = _heard_after_settling(rig)
        turn = drifts * (FOLLOW_SETTLE_SEC + SPILL_WINDOW_SEC + getattr(rig, "late_sec", 0.0))
        found.append(spill_shares(before, during, after, turn)[tone])
        before = after
    return np.array(found)


def _heard_after_settling(rig) -> np.ndarray:
    rig.sleep(FOLLOW_SETTLE_SEC + SPILL_WINDOW_SEC)
    return rig.mac_tones(SPILL_WINDOW_SEC)[0]


def follow(rig, followers: list[EarFollower], seconds: float,
           reaim: Callable[[list[EarFollower]], object] = lambda followers: None) -> None:
    """Correct the anti-tones from what the MacBook hears.

    It starts in silence, as nobody knows what the noise did since the last correction. If a tone
    can no longer be followed safely, it silences them all for good and says so: the tones share
    the speakers and the microphone. The anti-tones play on when it returns, without corrections,
    so measure at once, then `hush`.

    `reaim` is called after each correction, and may change the followers' aims if the head has moved
    (see `solve/ear_positions.py`).
    """
    hush(rig, followers)
    loop = getattr(followers[0], "loop", None)  # `solve/continuous_follow.py`, where it suits the desk
    if loop and loop(rig, followers, seconds, reaim):
        return
    planned = max(1, int(seconds / (FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC)))
    for reading in range(planned + MAX_CHECK_READINGS):
        if followers[0].lost or (reading >= planned and not any(f.checking for f in followers)):
            return
        rig.sleep(FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC)
        heard, at = rig.mac_tones(FOLLOW_WINDOW_SEC)
        if getattr(rig, "slips", 0):
            for follower in followers:
                follower.stop(SLIPPED)
        for follower, phasor, late in zip(followers, heard, _late_readings(rig, len(followers)), strict=True):
            follower.update(at, phasor, late)
        _stop_all_if_lost(followers)
        reaim(followers)
        _resume(rig, followers)


def _late_readings(rig, tones: int) -> list[tuple[float, complex] | None]:
    """Each tone at the end of the window just read, or None if another tone is too close to tell."""
    late, at = rig.mac_tones(FOLLOW_LATE_SEC)
    frequencies = np.array(getattr(rig, "frequencies", []), dtype=float)
    if len(frequencies) != tones:
        return [(at, end) for end in late]
    apart = [np.sum(np.abs(frequencies - one) < LATE_APART_HZ) == 1 for one in frequencies]
    return [(at, end) if alone else None for end, alone in zip(late, apart, strict=True)]


def hush(rig, followers: list[EarFollower]) -> None:
    """Silence, until the next `follow`. Anti-tones left playing drift away from the noise."""
    for follower in followers:
        follower.pause()
    _resume(rig, followers)


def _stop_all_if_lost(followers: list[EarFollower]) -> None:
    lost = next((f.lost for f in followers if f.lost), "")
    if lost:
        print("The anti-tones are off:", lost, flush=True)
        for follower in followers:
            follower.stop(lost)


def check_ear(rig, followers: list[EarFollower], side: str, ask: Callable[[str], object]) -> dict:
    """Compare the level of all the tones at one ear with the anti-tones on and off."""
    hush(rig, followers)
    ask(f"Hold the phone at your {side.upper()} ear again and press Enter.")
    follow(rig, followers, 3.0)
    if followers[0].lost:
        return {"side": side, "lost": followers[0].lost}
    on = np.linalg.norm(rig.phone_tones()[0])
    hush(rig, followers)
    rig.sleep(SETTLE_SEC)
    off = np.linalg.norm(rig.phone_tones()[0])
    reduction = 20.0 * math.log10(max(float(off), 1e-9) / max(float(on), 1e-9))
    print(f"{side} ear: {reduction:.1f} dB quieter with the anti-tones on", flush=True)
    return {"side": side, "reduction_db": reduction}


def _probe(args, turn: tuple, tones: int) -> np.ndarray:
    """Test tones for one window: a row per tone, a column per speaker."""
    return min(args.probe_amplitude, args.max_anti_amplitude) * np.tile(np.array(turn, dtype=complex), (tones, 1))


def _resume(rig, followers: list[EarFollower]) -> None:
    held = np.array([f.commands(0.0) for f in followers])  # at time 0: the held level, within the limit
    rig.play(held, np.array([f.drift for f in followers]))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-tones", type=int, default=5, choices=range(1, MAX_PHONE_TONES + 1))
    parser.add_argument("--probe-amplitude", type=float, default=0.06,
                        help="level of each test tone; fainter tones drown in the noise at the ear")
    parser.add_argument("--max-anti-amplitude", type=float, default=0.06,
                        help="per tone; the MacBook speakers seem to compress above this")
    parser.add_argument("--max-volume", type=int, default=40, choices=range(101), metavar="0-100",
                        help="the Mac's volume limit; if not given, first_run.py raises it for a loud noise")
    parser.add_argument("--window-sec", type=float, default=0.4, help="length of each MacBook test reading")
    parser.add_argument("--listen-sec", type=float, default=2.0, help="used to find the tone")
    parser.add_argument("--hold-sec", type=float, default=20.0, help="how long to cancel before checking the ears")
    parser.add_argument("--no-check", action="store_true", help="skip measuring the result at each ear")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT, help="checkout running the phone server")
    parser.add_argument("--run-root", type=Path, default=APP_ROOT / "runs" / "ears")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Set up the audio, run the steps, and always leave a report."""
    args = parse_args(argv)
    mac = MacAudio(ToneSet(SAMPLE_RATE, args.max_tones))
    lower_output_volume(args.max_volume)
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    report: dict = {"config": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}}
    try:
        stream.start()
        phone = Phone(args.server_url, args.server_root, STEADY_MIC)
        phone.prepare()
        cancel_at_ears(args, Rig(mac, phone), report)
    finally:
        stream.stop()
        stream.close()
        run_dir = args.run_root / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "report.json").write_text(json.dumps(report, indent=2))
        print("report:", run_dir / "report.json")
