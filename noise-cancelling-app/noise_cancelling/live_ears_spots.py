"""Measure many spots around each ear, so that the anti-tones can follow the head at high pitches. Start at `SpotEars`.

`scripts/live_cancel.py --ears --spots`. After the usual pause at each ear, the phone goes back to an ear and stays
there while the head moves about: move a little, hold, and it measures that spot. While cancelling, the anti-tones
are worked out from the spots nearest to where the camera sees the head (`solve/ear_positions.ears_at_spots`).
Tried in simulation only (docs/experiments/2026-12-27_11-00_following_the_ears_among_many_spots.md).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from noise_cancelling.first_run.recover import _common_factor
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.live_ears_hands import AT_EAR_SEC, seen_at_ear, wait_for
from noise_cancelling.live_ears_raw import ear_from
from noise_cancelling.solve.ear_positions import MeasuredPosition, Spots

SPOTS = 25  # at each ear: 7 to 9 dB at 900 Hz within 7 cm of where the head started, simulated
FEWEST = 10
NEW_M = 0.025  # a spot this far from all the others is worth measuring
STILL_M, STILL_SEC = 0.01, 0.5  # the head has stopped once it has stayed within this for so long
NO_NEW_SEC = 20.0  # without a new place for this long, that will be all
LOOK_SEC = 0.1


class SpotEars(LiveEars):
    spots: list[Spots] | None = None  # for the left and the right ear

    def calibrate(self) -> None:
        if self.head is None or self.take_raw is None:
            raise SystemExit("--spots needs the camera, and does not go with --holds or --extra-speaker")
        self.spots, self.use_saved = None, False  # spots are not kept for later runs
        super().calibrate()

    def phone_down(self) -> None:
        """Called once both ears are measured where the head is: the spots come before the phone is put down."""
        self.spots = [_around_ear(self, side, name) for side, name in enumerate(("LEFT", "RIGHT"))]
        super().phone_down()

    def command(self, line: str, at: str) -> str:
        if line in ("a", "w"):
            self.say("with --spots, m measures everything again")
            return ""
        return super().command(line, at)

    def mend_speakers(self, positions: list[MeasuredPosition]) -> list[MeasuredPosition] | None:
        before = self.references
        mended = super().mend_speakers(positions)
        if mended is not None and self.spots:
            factors = [_common_factor(old.paths, new.paths) for old, new in zip(before, self.references, strict=True)]
            self.spots = [_sounding_now(spots, factors) for spots in self.spots]
        return mended


def _sounding_now(spots: Spots, factors: list[complex]) -> Spots:
    heard = spots.heard.copy()
    heard[:, :, 1:] *= np.array(factors)[None, :, None]
    return Spots(spots.places, heard)


def _around_ear(session: SpotEars, side: int, name: str) -> Spots:
    wait_for(session, f"Hold the phone at your {name} ear again, screen towards the camera.",
             f"Phone at your {name.lower()} ear.", seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    session.say(f"keep the phone at your {name.lower()} ear and move your head a little, hold, and move again: "
                "a few centimetres to each side, forward and back, as far as you may get. It takes about 2 minutes.")
    places: list[np.ndarray] = []
    heard: list[np.ndarray] = []
    while len(places) < SPOTS:
        session.voice(f"Move a little, then hold. {len(places)} of {SPOTS}.")
        place = _new_place(session, places)
        if place is None:
            break
        if (spot := _measure(session, place)) is not None:
            places.append(place)
            heard.append(spot)
    if len(places) < FEWEST:
        raise SystemExit(f"only {len(places)} places were measured at your {name.lower()} ear, {FEWEST} are needed. "
                         "Keep your face in view, the phone at the ear and the noise on.")
    session.note("spots", side=name.lower(), places_m=places, heard=heard)
    session.say(f"{len(places)} places measured at your {name.lower()} ear")
    return Spots(np.array(places), np.array(heard))


def _new_place(session: SpotEars, places: list[np.ndarray]) -> np.ndarray | None:
    """Wait until the head is still somewhere not yet measured. None if it finds no such place."""
    since, began, held = session.clock(), None, None
    while session.clock() - since < NO_NEW_SEC:
        if (line := session.read()) is not None:
            session.leave_if_asked(line)
            return None  # Enter: that is enough
        seen = session.head.offset()
        if seen is None or any(np.linalg.norm(seen - one) < NEW_M for one in places):
            held = None
        elif held is None or np.linalg.norm(seen - held) > STILL_M:
            began, held = session.clock(), seen
        elif session.clock() - began >= STILL_SEC:
            return held
        session.sleep(LOOK_SEC)
    return None


def _measure(session: SpotEars, place: np.ndarray) -> np.ndarray | None:
    """One recording where the head is: tones by (noise, left, right). None if it cannot be trusted."""
    take: Callable = session.take_raw
    session.rig.play(np.zeros((len(session.references), 2), dtype=complex))
    session.rig.phone_clock = ""
    found = ear_from(take(len(session.references), False), session.rig.frequencies)
    after = session.head.offset()
    if found is None or found[1] or after is None or np.linalg.norm(after - place) > STILL_M:
        session.note("spot not taken", why="unsolved" if found is None else found[1] or "the head moved")
        return None
    return np.array([[ear.noise, *ear.paths] for ear in found[0]])
