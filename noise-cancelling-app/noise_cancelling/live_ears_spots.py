"""Measure a few places around each ear, so that high tones can follow the head. Start at `SpotEars`.

`scripts/live_cancel.py --ears --spots`. After the usual pause at each ear, the phone goes back to an ear and stays
there while the head goes to five places: as it usually is, then left, right, forward and back, holding at each
(`--spots 9` adds the four corners). While cancelling, the anti-tones are worked out from the places nearest to
where the camera sees the head (`solve/ear_positions.ears_at_spots`). Tried in simulation only
(docs/experiments/2026-12-27_12-00_fewer_places_for_following_the_ears.md).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from noise_cancelling.first_run.recover import _common_factor
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.live_ears_hands import AT_EAR_SEC, seen_at_ear, wait_for
from noise_cancelling.live_ears_raw import ear_from
from noise_cancelling.solve.ear_positions import MeasuredPosition, Spots

# Where the head goes, from where it usually is: (to the right, towards the screen), and how to say it. Five places
# keep most of what 25 give at 4 to 8 cm, simulated, in under a minute for both ears by estimate.
PLACES = (((0, 0), "as you usually sit"), ((-1, 0), "to the left"), ((1, 0), "to the right"),
          ((0, 1), "towards the screen"), ((0, -1), "back"), ((-1, 1), "left and forward"),
          ((1, 1), "right and forward"), ((-1, -1), "left and back"), ((1, -1), "right and back"))
FEWEST = 3
OUT_M = 0.06  # how far the head is asked to go
SHORT_OF_M = 0.02  # this much short of it will do
STILL_M, STILL_SEC = 0.01, 0.5  # the head has stopped once it has stayed within this for so long
GIVE_UP_SEC = 12.0  # a place not reached in this long is left out
LOOK_SEC = 0.1


class SpotEars(LiveEars):
    spots: list[Spots] | None = None  # for the left and the right ear
    count = 5  # how many of `PLACES` are measured

    def calibrate(self) -> None:
        if self.head is None or self.take_raw is None:
            raise SystemExit("--spots needs the camera, and does not go with --holds or --extra-speaker")
        self.spots, self.use_saved = None, False  # spots are not kept for later runs
        super().calibrate()

    def phone_down(self) -> None:
        """Called once both ears are measured where the head is: the spots come before the phone is put down."""
        usual = self.head.offset()  # where the head was as the ears were just measured
        usual = np.zeros(3) if usual is None else usual
        self.spots = [_around_ear(self, side, name, usual) for side, name in enumerate(("LEFT", "RIGHT"))]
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


def _around_ear(session: SpotEars, side: int, name: str, usual: np.ndarray) -> Spots:
    wait_for(session, f"Hold the phone at your {name} ear again, screen towards the camera, and sit as usual.",
             f"Phone at your {name.lower()} ear.", seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    session.say(f"keep the phone at your {name.lower()} ear and move your head with it where asked, about "
                f"{OUT_M * 100:.0f} cm, then hold until the next one. Enter skips a place.")
    places: list[np.ndarray] = []
    heard: list[np.ndarray] = []
    for number, (way, words) in enumerate(PLACES[: session.count], 1):
        session.say(f"{number} of {session.count}: {words}, and hold")
        session.voice(f"{words.capitalize()}. Hold.")
        place = _held(session, usual, np.array(way, dtype=float))
        if place is not None and (spot := _measure(session, place)) is not None:
            places.append(place)
            heard.append(spot)
    if len(places) < FEWEST:
        raise SystemExit(f"only {len(places)} places were measured at your {name.lower()} ear, {FEWEST} are needed. "
                         "Keep your face in view, the phone at the ear and the noise on.")
    session.note("spots", side=name.lower(), places_m=places, heard=heard)
    session.say(f"{len(places)} places measured at your {name.lower()} ear")
    return Spots(np.array(places), np.array(heard))


def _held(session: SpotEars, usual: np.ndarray, way: np.ndarray) -> np.ndarray | None:
    """Wait until the head is still where it was asked to go. None if it does not get there."""
    since, began, held = session.clock(), None, None
    while session.clock() - since < GIVE_UP_SEC:
        if (line := session.read()) is not None:
            session.leave_if_asked(line)
            return None
        seen = session.head.offset()
        if seen is None or not _there(seen - usual, way):
            held = None
        elif held is None or np.linalg.norm(seen - held) > STILL_M:
            began, held = session.clock(), seen
        elif session.clock() - began >= STILL_SEC:
            return held
        session.sleep(LOOK_SEC)
    return None


def _there(moved: np.ndarray, way: np.ndarray) -> bool:
    """Far enough each way it was asked to go. Sitting as usual is anywhere near where it began."""
    if not way.any():
        return float(np.linalg.norm(moved[:2])) < OUT_M - SHORT_OF_M
    return all(moved[axis] * way[axis] >= OUT_M - SHORT_OF_M for axis in (0, 1) if way[axis])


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
