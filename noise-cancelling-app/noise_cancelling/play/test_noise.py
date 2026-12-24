"""A noise to practise on, played on a second speaker. Optional: the room may be enough."""

from __future__ import annotations

import math

import numpy as np
from scipy.io import wavfile

from noise_cancelling.play.devices import open_output, resolve_output_device
from noise_cancelling.play.players import LoopSource, ToneSet

TONE_SAMPLE_RATE = 44_100
MAC_TONE_AMPLITUDE = 0.02  # as loud as a test tone, well under the cap on the anti-tones that answer it


class TestNoise:
    """Either tones (`--source-tones`) or a recording (`--source-wav`)."""

    __test__ = False  # not a pytest class

    def __init__(self, args, anti_device: int) -> None:
        device, _ = resolve_output_device(args.source_output_device, role="source")
        if device == anti_device:
            raise RuntimeError("source and anti output are the same device")
        self.tones = parse_tones(args.source_tones)
        self.later = parse_tones(args.add_tones)
        self.replace = args.replace
        if args.source_wav:
            self.player, rate = _recording(args.source_wav, args.source_peak)
        else:
            self.player, rate = _tone_player(self.tones, len(self.tones) + len(self.later)), TONE_SAMPLE_RATE
        self.stream = open_output(device, rate, self.player)

    def add_later_tones(self) -> list[float]:
        """Switch on the `--add-tones`, and return their frequencies."""
        if not self.later or not isinstance(self.player, ToneSet):
            return [f for f, _ in self.later]
        if self.replace:
            for i, (f, _) in enumerate(self.tones):
                self.player.set(i, f, 0.0, 0.0)
        for i, (f, a) in enumerate(self.later):
            self.player.set(len(self.tones) + i, f, a, i * 2.0)
        return [f for f, _ in self.later]


def mac_tone(anti_device: int, frequency_hz: float):
    """A stream that plays one tone on the left one of the speakers that cancel.

    For trying the whole run without a second speaker. It is much easier to cancel than a noise
    from across the room, as the right answer is to play its opposite from the same speaker.
    """
    player = ToneSet(TONE_SAMPLE_RATE, 1)
    player.set_balance(0, 1.0, 0.0)
    player.set(0, frequency_hz, MAC_TONE_AMPLITUDE, 0.0)
    return open_output(anti_device, TONE_SAMPLE_RATE, player)


def parse_tones(text: str) -> list[tuple[float, float]]:
    """Read "frequency:amplitude,frequency:amplitude"."""
    return [(float(f), float(a)) for f, a in (part.split(":") for part in text.split(",") if part)]


def change_source(player, gain: float, shift_sec: float) -> None:
    """Make the test noise louder or quieter and jump it in time."""
    if isinstance(player, LoopSource):
        player.gain *= gain
        player.position += int(shift_sec * player.sample_rate)
        return
    for i, (frequency_hz, amplitude, phase_rad) in enumerate(list(player.tones)):
        player.set(i, frequency_hz, amplitude * gain, phase_rad + 2.0 * math.pi * frequency_hz * shift_sec)


def _recording(path, peak: float) -> tuple[LoopSource, int]:
    rate, noise = wavfile.read(path)
    noise = noise.astype(float) if noise.ndim == 1 else noise.astype(float).mean(axis=1)
    noise *= peak / np.abs(noise).max()
    return LoopSource(noise, rate), rate


def _tone_player(tones: list[tuple[float, float]], count: int) -> ToneSet:
    player = ToneSet(TONE_SAMPLE_RATE, count)
    for i, (f, a) in enumerate(tones):
        player.set(i, f, a, i * 2.0)  # spread phases so the peaks do not add up
    return player
