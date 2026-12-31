"""What a calibration needs from the hardware: two speakers, the Mac microphone and the phone."""

from __future__ import annotations

import math
import time

import numpy as np

from noise_cancelling.first_run.loudness import louder
from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.listen.tones import find_tones, heard_tones
from noise_cancelling.phone.client import Phone
from noise_cancelling.play.mac_audio import DELAY_SEC, SAMPLE_RATE, START_SEC, MacAudio
from noise_cancelling.solve.calibrate import wait_for_reading
from noise_cancelling.solve.night import band_level
from noise_cancelling.testbed.mac_audio import (
    ensure_macos_output_volume,
    get_macos_output_volume,
    lower_output_volume,
)

SETTLE_SEC = 0.8
OTHER_SEC = 0.4
WEIGHED_TONES, WEIGHED_UP_TO_HZ = 3, 260.0  # by ear: tones weighed, and the highest that can be cancelled that way
VOLUME_CHECK_SEC = 1.0  # asking for the Mac's volume starts a program, so not at every reading
STALLED = "the Mac's sound stalled, which shifts the timing that everything was measured with"


class Rig:
    def __init__(self, mac: MacAudio, phone: Phone) -> None:
        self.mac = mac
        self.phone = phone
        self.frequencies: list[float] = []
        self.phone_clock = ""
        self.tone_floor_db = 30.0  # a tone this far under the loudest is left out
        self.settle_sec = SETTLE_SEC  # how much later a phone reading must start than the latest one had
        self._slips_before = 0
        self._volume: int | None = None  # as `watch` found it
        self._volume_checked = 0.0
        self.volume_check_sec = VOLUME_CHECK_SEC
        self.listen_ahead = False  # nothing has been played yet, so the first listening may use what was heard
        self.waits_until_heard = False  # for ear mode: others work out their own waits
        self._changed = False  # the speakers were told something that `sleep` has not yet waited for
        self.may_turn_up = False  # only where the user gave no volume limit of their own
        self.volume_set: int | None = None  # what `turn_up` last chose
        self.weigh_tones = False  # choose among the tones by how loud they sound to ears, not to the microphone
        self.tones_heard: list[dict[str, float]] = []  # as weighed, the one chosen first,
        self.share_left_heard = 0.0  # and the share of what ears hear of them that the others make

    @property
    def slips(self) -> int:
        """Stalls of the sound system since `find_tones`, which is where a calibration starts."""
        return self.mac.slips - self._slips_before

    def watch(self) -> None:
        """Start a calibration: whatever `spoiled` reports is a change from now on.

        A volume that was turned up since the last calibration is turned down again. It is never turned up.
        """
        if self._volume is not None:
            lower_output_volume(self._volume)
        self._volume = get_macos_output_volume().get("volume")
        self._slips_before = self.mac.slips

    def turn_up(self, reach: float) -> tuple[int, int] | None:
        """Raise the volume if the speakers reach too little against the noise: the old and new volume."""
        now = get_macos_output_volume().get("volume")
        percent = louder(now, reach) if self.may_turn_up and now is not None else None
        if percent is None or not ensure_macos_output_volume(percent).get("ok"):
            return None
        self._volume, self.volume_set = None, percent  # or `watch` would turn it down again
        return now, percent

    def spoiled(self) -> str:
        """Why what was measured since `watch` no longer holds, or "" if it still does."""
        if self.slips:
            return STALLED
        if time.monotonic() - self._volume_checked < self.volume_check_sec:
            return ""
        self._volume_checked = time.monotonic()
        now = get_macos_output_volume().get("volume")
        if None in (now, self._volume) or abs(now - self._volume) <= 1:  # macOS rounds what it is told
            return ""
        return f"the Mac's volume changed from {self._volume} to {now}"

    def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
        """The strongest steady tones the MacBook hears. Everything after works on these."""
        self._slips_before = self.mac.slips
        wait = listen_sec
        if self.listen_ahead:  # once: later the latest sound may hold our own
            self.listen_ahead = False
            early = self.mac.heard_samples / SAMPLE_RATE - START_SEC
            wait = max(0.0, listen_sec - max(0.0, early))
        time.sleep(wait)
        found = find_tones(self.mac.recent(listen_sec)[0], SAMPLE_RATE,
                           max_tones=max(max_tones, WEIGHED_TONES) if self.weigh_tones else max_tones,
                           max_below_strongest_db=self.tone_floor_db)
        if self.weigh_tones and found:
            self.tones_heard, self.share_left_heard = heard_tones(found, WEIGHED_UP_TO_HZ)
            found = self.tones_heard[:max_tones]
        if not found:
            raise SystemExit("no steady tone to cancel")
        self.frequencies = [tone["frequency_hz"] for tone in found]
        return self.frequencies

    def retune(self, drifts: list[float]) -> None:
        """Move each tone's frequency by its drift in rad/s, to where the noise really is."""
        pairs = zip(self.frequencies, drifts, strict=True)
        self.frequencies = [tone + drift / (2.0 * math.pi) for tone, drift in pairs]

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        """Play `commands` (a row per tone: left, right), each turning at its drift in rad/s.

        A command says how the tone is to be heard by the speakers' paths, measured at its own pitch. A tone off
        that pitch is heard the delay later, so by then it has turned on: it is played that much ahead.
        """
        player = self.mac.player
        drifts = np.zeros(len(self.frequencies)) if drifts is None else np.asarray(drifts, dtype=float)
        commands = np.asarray(commands) * np.exp(1j * drifts * (self.mac.loop_delay_sec() or DELAY_SEC))[:, None]
        with player.together():
            for i, (tone, command, drift) in enumerate(zip(self.frequencies, commands, drifts, strict=True)):
                frequency = tone + drift / (2.0 * math.pi)
                player.align(i, frequency)
                player.set_balance(i, command[0], command[1])
                player.set(i, frequency, 1.0, 0.0)
        self._changed = True

    def played_sec(self) -> float:
        """The speakers' clock, which each tone's turning is counted on."""
        return self.mac.player.clock_sec()

    def loop_delay_sec(self) -> float | None:
        return self.mac.loop_delay_sec()

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        """Each tone's phasor at the MacBook over the latest `seconds`, and the middle of that window."""
        readings = [self.mac.tone(frequency, seconds) for frequency in self.frequencies]
        return np.array([phasor for phasor, _ in readings]), readings[-1][1]

    def other_sound(self) -> float:
        """How loud the MacBook hears what is above the hums, as `solve/night.py` listens for rustling."""
        return band_level(self.mac.recent(OTHER_SEC)[0], SAMPLE_RATE)

    def phone_tones(self) -> tuple[np.ndarray, float, float]:
        """The tones at the phone from a window that started after now: phasors, time, length."""
        if self._changed:  # or the reading could be of what was played before
            self.sleep(0.0)
        self.phone.listen_for(self.frequencies)
        first = wait_for_reading(self.phone, self.frequencies)[1]
        bank, _ = wait_for_reading(self.phone, self.frequencies, first + self.settle_sec)
        readings, _, _ = bank_measurements(bank, len(self.frequencies))
        if self.phone_clock and readings[0].clock_id != self.phone_clock:
            raise RuntimeError("the phone microphone restarted: run again")
        self.phone_clock = readings[0].clock_id
        return np.array([r.phasor for r in readings]), readings[0].time_sec, float(bank["window_sec"])

    def phone_latest(self) -> tuple[np.ndarray, float] | None:
        """The phone's latest reading of the tones without waiting for a new one, or None if it has none."""
        try:
            bank = self.phone.tone_bank()
        except OSError:
            return None
        if not bank or [t["target_frequency_hz"] for t in bank["tones"]] != self.frequencies:
            return None
        read = bank_measurements(bank, len(self.frequencies))
        if read is None:
            return None
        if self.phone_clock and read[0][0].clock_id != self.phone_clock:
            raise RuntimeError("the phone microphone restarted")
        return np.array([r.phasor for r in read[0]]), read[0][0].time_sec

    def wait_for_phone(self, timeout_sec: float) -> bool:
        """Ask for readings until the phone answers again. Its app may have started its microphone anew."""
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            self.phone_clock = ""  # each hold stands on its own, so a new clock does no harm between them
            try:
                self.phone_tones()
                return True
            except RuntimeError:
                pass
            except OSError:  # the phone server is out of reach, which fails at once: no busy loop
                time.sleep(1.0)
        return False

    @property
    def late_sec(self) -> float:
        """How much later than usual the speakers are heard: more where the Mac keeps much sound in hand."""
        if not self.waits_until_heard:
            return 0.0
        return max(0.0, (self.mac.loop_delay_sec() or DELAY_SEC) - DELAY_SEC)

    def sleep(self, seconds: float) -> None:
        """`seconds`, and after a new command also as long as that takes longer than usual to be heard."""
        time.sleep(seconds + (self.late_sec if self._changed else 0.0))
        self._changed = False
