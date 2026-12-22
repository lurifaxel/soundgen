"""The anti-tones being played: one frequency, one controller and one speaker slot each."""

from __future__ import annotations

from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.controller import AntiToneCommand, PhasorConfig, PhasorController
from noise_cancelling.solve.path_model import PathModel


class AntiTones:
    def __init__(self, player: ToneSet, model: PathModel | None, *, probe_amplitude: float, max_amplitude: float):
        self.player = player
        self.model = model  # the measured speaker path, in "reuse" mode
        self.probe_amplitude = probe_amplitude
        self.max_amplitude = max_amplitude
        self.frequencies: list[float] = []
        self.controllers: list[PhasorController] = []

    def add(self, frequency_hz: float) -> None:
        self.frequencies.append(frequency_hz)
        self.controllers.append(self._controller(frequency_hz))

    def replace(self, index: int, frequency_hz: float) -> None:
        self.frequencies[index], self.controllers[index] = frequency_hz, self._controller(frequency_hz)

    def apply(self, index: int, command: AntiToneCommand) -> None:
        frequency = self.frequencies[index] + command.frequency_offset_hz
        if self.model and command.amplitude > 0 and self.player.tones[index][1] == 0:
            self.player.align(index, frequency)
        self.player.set(index, frequency, command.amplitude, command.phase_rad)

    def gone(self) -> list[int]:
        """The slots whose tone has stopped."""
        return [i for i, controller in enumerate(self.controllers) if is_gone(controller)]

    def _controller(self, frequency_hz: float) -> PhasorController:
        config = PhasorConfig(
            probe_amplitude=self.probe_amplitude,
            max_amplitude=self.max_amplitude,
            baseline_windows=3 if self.model else 6,
            recalibrate_after=6,
        )
        return PhasorController(config, self.model.for_tone(frequency_hz) if self.model else None)


def is_gone(controller: PhasorController) -> bool:
    """The tone this controller cancelled has stopped: its anti-tone has faded away."""
    return controller.state == "track" and abs(controller.knob) < 0.15 * controller.solved_amplitude
