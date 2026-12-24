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
from noise_cancelling.quiet_test.analyse import ears, open_audio, sweeps
from noise_cancelling.quiet_test.sounds import LOUD_HZ, WEAK_AMPLITUDE, WEAK_HZ

SWEEPS = 3  # from each speaker, each time the delay is measured
SWEEP_EVERY_SEC = 0.9

# All tones, and their harmonics here, keep 10 Hz from the multiples of 50 Hz that mains hum has.
SPEAKER_HZ = (110.0, 160.0, 210.0, 310.0)
STEP_SETTLE_SEC = 0.4
STEP_WINDOW_SEC = 0.5

GAIN_STAGES = (("before", False, 1), ("loud", True, 2), ("after", False, 1))  # name, loud tone on, recordings
GAIN_RECORDING_SEC = 10.0  # as long as the phone app has been seen to upload
READ_EVERY_SEC = 0.1

EAR_HZ = (110.0, 160.0, 210.0, 270.0, 340.0, 460.0, 610.0, 820.0)  # as many as the phone reports at once
# Each speaker in both phases, so that a hum in the room drops out, and again to show a phone that moved.
EAR_TURNS = ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0), (0, 1))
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


def run_steps(session: Session, bench: Bench, recording_sec: float = GAIN_RECORDING_SEC) -> None:
    session.attempt("the delay test", lambda: time_the_sound(session, bench, "start"),
                    lambda _: _unheard_sweeps(session),
                    before="Put the phone flat on the desk in front of the keyboard, keep the room quiet and "
                           "press Enter. Leave everything alone until asked: this takes about two minutes.")
    session.tell("Tones from each speaker, a little louder each time.")
    step_the_speakers(session, bench)
    session.tell("A weak tone, with a louder one coming and going.")
    session.attempt("the phone gain test", lambda: step_the_level(session, bench, recording_sec))
    time_the_sound(session, bench, "middle")
    for side in SIDES:
        session.attempt(f"the {side.upper()} ear hold", lambda side=side: hold(session, bench, side),
                        lambda _, side=side: _bad_hold(session, side),
                        before=f"Hold the phone at your {side.upper()} ear, microphone by the ear, and press Enter. "
                               "Keep still for about half a minute.")
    time_the_sound(session, bench, "end")


def time_the_sound(session: Session, bench: Bench, when: str) -> bool:
    """Sweeps from each speaker, to see how long the sound takes to come back to the MacBook."""
    bench.use(())
    bench.rig.sleep(0.5)
    for _ in range(SWEEPS):
        for speaker, side in enumerate(SIDES):
            session.log.event("sweep", when=when, speaker=side, start_sample=bench.mac.heard_samples)
            bench.mac.player.play_sweep(speaker)
            bench.rig.sleep(SWEEP_EVERY_SEC)
    return True  # done, so that the user may go on if the check finds fault with it


def step_the_speakers(session: Session, bench: Bench) -> None:
    """Each speaker plays each tone louder and louder, up to the loudest that cancelling may use."""
    probe, most = session.args.probe_amplitude, session.args.max_anti_amplitude
    bench.use(SPEAKER_HZ)
    for speaker, side in enumerate(SIDES):
        for tone, frequency in enumerate(SPEAKER_HZ):
            for amplitude in (0.0, probe, (probe + most) / 2.0, most):
                commands = np.zeros((len(SPEAKER_HZ), 2), dtype=complex)
                commands[tone, speaker] = amplitude
                bench.rig.play(commands)
                bench.rig.sleep(STEP_SETTLE_SEC)
                start = bench.mac.heard_samples
                bench.rig.sleep(STEP_WINDOW_SEC)
                session.log.event("speaker_step", speaker=side, frequency_hz=frequency, amplitude=amplitude,
                                  start_sample=start, samples=int(STEP_WINDOW_SEC * SAMPLE_RATE))
    bench.use(())


def step_the_level(session: Session, bench: Bench, recording_sec: float) -> None:
    """Does the phone turn its microphone down when it gets louder, and up again after?"""
    bench.use((WEAK_HZ, LOUD_HZ))
    usual, bench.phone.recording_sec = bench.phone.recording_sec, recording_sec
    session.log.event("gain_start")  # when tried again, the readings before this do not count
    try:
        for stage, loud, recordings in GAIN_STAGES:
            level = session.args.max_anti_amplitude if loud else 0.0
            bench.rig.play(np.array([[WEAK_AMPLITUDE] * 2, [level] * 2], dtype=complex))
            session.log.event("gain_stage", stage=stage, start_sample=bench.mac.heard_samples)
            for _ in range(recordings):
                _watch_the_phone(session, bench, stage, recording_sec)
                end = bench.mac.heard_samples  # the upload may take long, and nothing is read meanwhile
                bench.rig.finish()
            session.log.event("gain_stage_end", stage=stage, start_sample=end)
    finally:
        bench.phone.recording_sec = usual
        bench.use(())


def _watch_the_phone(session: Session, bench: Bench, stage: str, seconds: float) -> None:
    """Log each new tone reading that the phone sends."""
    wanted = [WEAK_HZ, LOUD_HZ]
    bench.phone.listen_for(wanted)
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


def hold(session: Session, bench: Bench, side: str) -> bool:
    """How each speaker sounds at one ear."""
    bench.use(EAR_HZ)
    session.log.event("ear_start", side=side)
    try:
        for turn in EAR_TURNS:
            command = session.args.probe_amplitude / 2.0 * np.array(turn, dtype=complex)  # eight tones at once
            bench.rig.play(np.tile(command, (len(EAR_HZ), 1)))
            phasors, at, _ = bench.rig.phone_tones()
            session.log.event("ear_reading", side=side, command=command, frequencies_hz=EAR_HZ,
                              phasors=phasors, time_sec=at)
        bench.rig.finish()
        return True
    finally:
        bench.use(())


def _unheard_sweeps(session: Session) -> str:
    found = sweeps(open_audio(session.log.folder), read_events(session.log.folder))[-2 * SWEEPS:]
    for side in SIDES:
        if not any(s["speaker"] == side and s["heard"] for s in found):
            return (f"the {side} speaker was not heard. Check the Mac's output device and volume, and that the "
                    "terminal may use the microphone.")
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
