"""Quiet where the phone lies, beside your head, after one measurement there. Start at `BesideEars`.

`scripts/phone_beside.py` runs it. It waits for a steady tone, asks for the phone to be put down about 20 cm beside the
head, and after one Enter measures there once, as ear mode measures one ear (`live_ears_raw.py`), and cancels at
`STRENGTH` of what would silence that spot: the ears are not quite where the phone is. The MacBook follows the noise, so
the phone is only listened to for the measurement. The command says it: space off and on, q stops.
Why: docs/experiments, "the phone as an extra microphone" (simulated).
"""

from __future__ import annotations

from dataclasses import replace

from noise_cancelling.live_ears import NOW, LiveEars
from noise_cancelling.solve.ear_positions import MeasuredPosition

# Of the anti-tone that silences the phone's spot: gives up a little there, and is louder at the ears less often.
STRENGTH = 0.7
PUT_DOWN = ("Put the phone down about 20 cm beside your head, its microphone up, sit or lie as you will and press "
            "Enter. Leave it there.")
QUIET = "Cancelling, aimed beside your head. Space switches the anti-tone off and on, q stops."
WORDS = {"at the ears, the left ear only": "cancelling beside your head", "your left ear": "the phone's spot",
         "left ear": "phone's spot"}


class BesideEars(LiveEars):
    phone_lies = True  # it is where it will stay: nothing is asked before the recording

    def __init__(self, *args, tell=print, **how) -> None:
        super().__init__(*args, tell=lambda words: tell(_reword(words)), **{**how, "store": None, "start": "ears",
                                                                            "positions": 1, "check_sides": ()})
        self.aimed, self.sides = "l", (0,)

    def calibrate(self) -> None:
        self._wait_for_a_tone()
        self.ask(PUT_DOWN)
        super().calibrate()

    def _wait_for_a_tone(self) -> None:
        told = False
        while True:
            try:
                self.rig.find_tones(self.args.listen_sec, self.args.max_tones)
                return
            except SystemExit:
                if not told:
                    self.say(f"{NOW}waiting for a steady tone. Turn the noise on (q stops).")
                    told = True
            if (line := self.read()) is not None:
                self.leave_if_asked(line)
            self.sleep(0.5)

    def phone_down(self) -> None:
        """It already is."""

    def _measured(self, positions: list[MeasuredPosition]) -> None:
        super()._measured([weaker(position, STRENGTH) for position in positions])


def weaker(position: MeasuredPosition, strength: float) -> MeasuredPosition:
    """As if the speakers reached the spot that much better, so that the aim asks that much less of them."""
    tones = [[replace(ear, paths=ear.paths / strength) for ear in tone] for tone in position.tones]
    return replace(position, tones=tones)


def _reword(words: str) -> str:
    if words.startswith("Quiet at your ears"):  # its keys for ears and phone do not fit here
        return QUIET
    for said, meant in WORDS.items():
        words = words.replace(said, meant)
    return words
