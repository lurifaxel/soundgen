"""The steps of the quiet test, in order. Start at `run_steps`.

A step plays something and logs what was played and when. The results are worked out from the saved
files by `analyse.py`, so what is saved is always enough to work them out again.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.ear_session import MAX_MISFIT
from noise_cancelling.first_run.guide import SIDES, Session
from noise_cancelling.first_run.recording import RecordingPhone, RecordingRig
from noise_cancelling.first_run.session_log import read_events
from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.quiet_test.analyse import ears, gain, open_audio, speakers, sweeps
from noise_cancelling.quiet_test.sounds import LOUD_HZ, WEAK_AMPLITUDE, WEAK_HZ
from noise_cancelling.solve.calibrate import wait_for_reading

SWEEP_EVERY_SEC = 0.7  # longer than a sweep and the longest delay together

# All tones, and their harmonics here, keep 10 Hz from the multiples of 50 Hz that mains hum has.
SPEAKER_HZ = (110.0, 160.0, 210.0, 310.0)
# Tones played together, one from each speaker, whose harmonics stay clear of each other.
SPEAKER_PAIRS = ((110.0, 310.0), (310.0, 110.0), (160.0, 210.0), (210.0, 160.0))
STEP_SETTLE_SEC = 0.3
STEP_WINDOW_SEC = 0.4

# Name, loud tone on, seconds. The loud one lasts twice as long as a slow gain control takes (5 s).
GAIN_STAGES = (("before", False, 6.0), ("loud", True, 10.0), ("after", False, 5.0))
LONG_GAIN_STAGES = (("before", False, 10.0), ("loud", True, 20.0), ("after", False, 10.0))  # for a slow gain
GAIN_RECORDING_SEC = 4.0  # shorter than any stage, so that it uploads while the readings go on
READ_EVERY_SEC = 0.1

HOLD_RECORDING_SEC = 10.0  # as long as the phone app has been seen to upload
# Between a change of tones and a reading that counts: the way to the phone, echoes, and late readings.
TURN_SETTLE_SEC = 0.7
EAR_HZ = (110.0, 160.0, 210.0, 270.0, 340.0, 460.0, 610.0, 820.0)  # as many as the phone reports at once
# Each speaker in both phases, so that a hum in the room drops out, and again to show a phone that moved.
EAR_TURNS = ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0), (0, 1))
DONE = "Done with this part. Talk all you like until you press Enter again."
MAX_ALIKE = 0.1  # levels at the two ears closer than this: the phone was not moved


@dataclass
class Bench:
    """The hardware, or what stands in for it."""

    rig: RecordingRig
    mac: MacAudio
    phone: RecordingPhone

    def use(self, frequencies: tuple[float, ...]) -> None:
        """Silence everything, and take these as the tones that `rig.play` plays."""
        for slot in range(self.mac.player.count):
            self.mac.player.set(slot, 0.0, 0.0)
        self.rig.rig.frequencies = list(frequencies)


def run_steps(session: Session, bench: Bench, *, long_gain: bool = False) -> None:
    """Four parts. It only needs to be quiet during each, and one that was disturbed can be done again."""
    session.attempt("the speaker test", lambda: test_the_speakers(session, bench),
                    lambda _: _unheard_sweeps(session) or _disturbed(session),
                    before="Part 1 of 4: put the phone flat on the desk in front of the keyboard and press Enter. "
                           "About 10 seconds of quiet.")
    stages, quiet = (LONG_GAIN_STAGES, 45) if long_gain else (GAIN_STAGES, 25)
    session.attempt("the phone gain test", lambda: test_the_gain(session, bench, stages),
                    lambda _: _unclear_gain(session),
                    before=f"Part 2 of 4: leave the phone where it is and press Enter. About {quiet} seconds of quiet.")
    for part, side in enumerate(SIDES, start=3):
        session.attempt(f"the {side.upper()} ear hold",
                        lambda side=side: hold(session, bench, side, last=side == SIDES[-1]),
                        lambda _, side=side: _bad_hold(session, side),
                        before=f"Part {part} of 4: hold the phone at your {side.upper()} ear, microphone by the ear, "
                               "and press Enter. Keep still and quiet for about 10 seconds.")


def test_the_speakers(session: Session, bench: Bench) -> bool:
    time_the_sound(session, bench, "start", rounds=2)
    step_the_speakers(session, bench)
    session.tell(DONE)
    return True  # done, so that the user may go on if the check finds fault with it


def test_the_gain(session: Session, bench: Bench, stages: tuple) -> bool:
    step_the_level(session, bench, stages)
    time_the_sound(session, bench, "middle")
    session.tell(DONE)
    return True


def time_the_sound(session: Session, bench: Bench, when: str, rounds: int = 1) -> None:
    """Sweeps from each speaker, to see how long the sound takes to come back to the MacBook."""
    bench.use(())
    bench.rig.sleep(0.3)
    for _ in range(rounds):
        for speaker, side in enumerate(SIDES):
            session.log.event("sweep", when=when, speaker=side, start_sample=bench.mac.heard_samples)
            bench.mac.player.play_sweep(speaker)
            bench.rig.sleep(SWEEP_EVERY_SEC)


def step_the_speakers(session: Session, bench: Bench) -> None:
    """Each speaker plays each tone at the test level, and at the loudest that cancelling may use."""
    bench.use(SPEAKER_HZ)
    session.log.event("speakers_start")  # when tried again, the steps before this do not count
    _speaker_room(session, bench)
    for pair in SPEAKER_PAIRS:
        for amplitude in (session.args.probe_amplitude, session.args.max_anti_amplitude):
            commands = np.zeros((len(SPEAKER_HZ), 2), dtype=complex)
            for speaker, frequency in enumerate(pair):
                commands[SPEAKER_HZ.index(frequency), speaker] = amplitude
            bench.rig.play(commands)
            window = _window(bench)
            for side, frequency in zip(SIDES, pair, strict=True):
                session.log.event("speaker_step", speaker=side, frequency_hz=frequency, amplitude=amplitude, **window)
    bench.rig.play(np.zeros((len(SPEAKER_HZ), 2), dtype=complex))
    _speaker_room(session, bench)
    bench.use(())


def _speaker_room(session: Session, bench: Bench) -> None:
    session.log.event("speaker_room", **_window(bench))


def _window(bench: Bench) -> dict[str, int]:
    """Let the sound settle, then wait for one window of it."""
    bench.rig.sleep(STEP_SETTLE_SEC)
    start = bench.mac.heard_samples
    bench.rig.sleep(STEP_WINDOW_SEC)
    return {"start_sample": start, "samples": int(STEP_WINDOW_SEC * SAMPLE_RATE)}


def step_the_level(session: Session, bench: Bench, stages: tuple) -> None:
    """Does the phone turn its microphone down when it gets louder, and up again after?"""
    bench.use((WEAK_HZ, LOUD_HZ))
    session.log.event("gain_start")  # when tried again, the readings before this do not count
    try:
        for stage, loud, seconds in stages:
            level = session.args.max_anti_amplitude if loud else 0.0
            bench.rig.play(np.array([[WEAK_AMPLITUDE] * 2, [level] * 2], dtype=complex))
            session.log.event("gain_stage", stage=stage, start_sample=bench.mac.heard_samples)
            _watch_the_phone(session, bench, stage, seconds)
            session.log.event("gain_stage_end", stage=stage, start_sample=bench.mac.heard_samples)
    finally:
        bench.use(())
        bench.rig.finish()


def _watch_the_phone(session: Session, bench: Bench, stage: str, seconds: float) -> None:
    """Log each new tone reading that the phone sends."""
    wanted = [WEAK_HZ, LOUD_HZ]
    _listen(bench, wanted, GAIN_RECORDING_SEC)
    session.log.event("gain_recording", stage=stage, capture=bench.phone.wanted)
    end = bench.mac.heard_samples + int(seconds * SAMPLE_RATE)
    seen, latest = 0, None
    while bench.mac.heard_samples < end:
        bench.rig.sleep(READ_EVERY_SEC)
        bank = bench.phone.tone_bank()
        if not bank or [t["target_frequency_hz"] for t in bank["tones"]] != wanted:
            continue
        found = bank_measurements(bank, len(wanted))
        if found and found[1] != latest:
            readings, latest, _ = found
            seen += 1
            session.log.event("gain_reading", stage=stage, sample=bench.mac.heard_samples,
                              clock_id=readings[0].clock_id, time_sec=readings[0].time_sec,
                              phasors=[r.phasor for r in readings])
    if not seen:
        raise RuntimeError("the phone did not report the tones. Is the app open and connected?")


def _listen(bench: Bench, frequencies: list[float], recording_sec: float) -> None:
    """Have the phone report these tones, and record what it hears meanwhile."""
    usual, bench.phone.recording_sec = bench.phone.recording_sec, recording_sec
    bench.phone.listen_for(frequencies)
    bench.phone.recording_sec = usual


def hold(session: Session, bench: Bench, side: str, *, last: bool) -> bool:
    """How each speaker sounds at one ear. The phone keeps listening while the tones change."""
    bench.use(EAR_HZ)
    wanted = list(EAR_HZ)
    session.log.event("ear_start", side=side)
    try:
        _listen(bench, wanted, HOLD_RECORDING_SEC)
        wait_for_reading(bench.phone, wanted)
        for turn in EAR_TURNS:
            command = session.args.probe_amplitude / 2.0 * np.array(turn, dtype=complex)  # eight tones at once
            bench.rig.rig.play(np.tile(command, (len(EAR_HZ), 1)))  # without waiting for the phone's recording
            now, start = wait_for_reading(bench.phone, wanted)
            bank, _ = wait_for_reading(bench.phone, wanted, start + now["window_sec"] + TURN_SETTLE_SEC)
            readings, _, _ = bank_measurements(bank, len(wanted))
            session.log.event("ear_reading", side=side, command=command, frequencies_hz=EAR_HZ,
                              phasors=[r.phasor for r in readings], time_sec=readings[0].time_sec,
                              clock_id=readings[0].clock_id)
        if last:
            time_the_sound(session, bench, "end")  # inside the last quiet spell
        return True
    finally:
        bench.use(())
        session.tell(DONE)
        bench.rig.finish()


def _unheard_sweeps(session: Session) -> str:
    found = sweeps(open_audio(session.log.folder), read_events(session.log.folder))[-4:]
    for side in SIDES:
        if not any(s["speaker"] == side and s["heard"] for s in found):
            return (f"the {side} speaker was not heard. Check the Mac's output device and volume, and that the "
                    "terminal may use the microphone.")
    return ""


def _disturbed(session: Session) -> str:
    found = speakers(open_audio(session.log.folder), list(read_events(session.log.folder)))
    if any(s["disturbed"] for s in found):
        return ("the sound did not hold still, as when someone talks. Try again when it is quiet. If it was quiet, "
                "go on: the Mac's microphone may be changing its gain.")
    return ""


def _unclear_gain(session: Session) -> str:
    folder = session.log.folder
    found = gain(folder, open_audio(folder), list(read_events(folder)))
    if found is None or found["verdict"] == "unclear":
        return "no clear answer. Try again when it is quiet, or with the Mac louder if it was."
    return ""


def _bad_hold(session: Session, side: str) -> str:
    found = ears(read_events(session.log.folder))
    paths = np.abs(found[side]["paths"])  # tone, speaker
    if found[side]["misfit"] > MAX_MISFIT:
        return (f"the readings are unsteady ({found[side]['misfit']:.0%} unexplained). Hold still in a quiet room, "
                "with the phone's microphone uncovered.")
    for speaker, name in enumerate(SIDES):
        if np.all(paths[:, speaker] < 0.05 * paths[:, 1 - speaker]):
            return f"the phone did not hear the {name} speaker."
    other = found.get("left") if side == "right" else None
    if other:
        before = np.abs(other["paths"])
        if np.linalg.norm(paths - before) < MAX_ALIKE * np.linalg.norm(before):
            return "the readings are the same as for the other ear. Did the phone move to this ear?"
    return ""
