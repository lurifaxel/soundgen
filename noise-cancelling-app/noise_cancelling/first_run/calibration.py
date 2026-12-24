"""Use what an earlier run measured at the ears again, so that a restart needs no new ear holds.

Every run's `report.json` is the saved calibration; it stays in `runs/`, which git ignores. It holds only
for the same noise from the same place, with the Mac where it was. `load` reads it and `ears_today` carries
it over to the present speaker test.

The ears were measured against commands the sound system then delayed by some amount, at some volume.
Both differ after a restart. The speaker test at the MacBook microphone sees the same change, so the
saved ear paths are multiplied by it, speaker by speaker.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.session_log import decode
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition

EAR_DROP_DB = 6.0  # an ear this much less quiet than when the calibration was saved: measure again
DEEP_DB = 20.0  # more reduction than this is luck with one reading, and not expected again
SAME_TONE_HZ = 0.5  # further off, the paths measured at the old pitch are not the paths of the new one


@dataclass
class Calibration:
    tones_hz: list[float]
    speakers: list[np.ndarray]  # each tone's left and right speaker to the MacBook microphone
    places: list[MeasuredPosition]  # the ears at each head position
    ears_db: dict[str, float]  # what the ear check found then


def load(folder: Path, rehearsal: bool = False) -> Calibration:
    try:
        report = decode(json.loads((folder / "report.json").read_text(encoding="utf-8")))
        saved = report["calibration"]
        if report["rehearsal"] != rehearsal or not report.get("saved_calibration_fits", True):
            raise ValueError("a rehearsal, or a calibration found not to fit")  # rehearsals reuse only rehearsals
        places = [MeasuredPosition(np.array(place["offset_m"]),
                                   [[EarResponse(e["noise"], np.asarray(e["paths"])) for e in ears]
                                    for ears in place["ears"]])
                  for place in saved["places"]]
        checked = {check["side"]: check["reduction_db"] for check in report["ears"]}
        # A reused run keeps what the holds' own run found, so that the bar does not sink run by run.
        return Calibration(saved["tones_hz"], [np.asarray(paths) for paths in saved["speakers"]], places,
                           saved.get("ears_db", checked))
    except (OSError, KeyError, ValueError) as problem:
        raise SystemExit(f"{folder} holds no finished calibration ({problem!r}): run without --reuse") from problem


def kept(tones_hz: list[float], references: list, places: list[MeasuredPosition]) -> dict:
    """What goes in the report for a later run to `load`. The tones and paths are those of one speaker test."""
    return {"tones_hz": tones_hz, "speakers": [r.paths for r in references],
            "places": [{"offset_m": p.offset.tolist(),
                        "ears": [[{"noise": e.noise, "paths": e.paths} for e in tone] for tone in p.tones]}
                       for p in places]}


def last(sessions: Path, rehearsal: bool = False) -> Path:
    """The newest session that can be reused."""
    for folder in sorted(sessions.glob("*"), reverse=True):
        try:
            load(folder, rehearsal)
        except SystemExit:
            continue
        return folder
    raise SystemExit(f"no finished calibration in {sessions}: run without --reuse")


def ears_today(saved: Calibration, tones_hz: list[float], references: list) -> tuple[list[MeasuredPosition], float]:
    """The saved places with the speaker paths as they are now, and how unlike the two speakers changed.

    Raises `ValueError` if the noise is not at the pitch it was.
    """
    if len(tones_hz) != len(saved.tones_hz) or not np.allclose(tones_hz, saved.tones_hz, rtol=0.0,
                                                               atol=SAME_TONE_HZ):
        was, now = (", ".join(f"{f:.1f}" for f in tones) for tones in (saved.tones_hz, tones_hz))
        raise ValueError(f"the noise was at {was} Hz and is now at {now} Hz")
    changes = [speaker_change(before, now.paths) for before, now in zip(saved.speakers, references, strict=True)]
    places = [MeasuredPosition(place.offset, [[EarResponse(e.noise, e.paths * ratio) for e in ears]
                                              for ears, (ratio, _) in zip(place.tones, changes, strict=True)])
              for place in saved.places]
    return places, max(unlike for _, unlike in changes)


def ear_still_fits(then_db: float, now_db: float) -> bool:
    return now_db >= max(0.0, min(then_db, DEEP_DB) - EAR_DROP_DB)


def speaker_change(saved: np.ndarray, now: np.ndarray) -> tuple[np.ndarray, float]:
    """How each speaker's path to the MacBook microphone changed, and how unlike each other the two did.

    A new delay or volume changes both alike. Something moved, the lid or the desk, does not.
    """
    ratio = now / saved
    common = np.sqrt(ratio[0] * ratio[1])
    if abs(ratio[0] + common) < abs(ratio[0] - common):
        common = -common
    return ratio, float(np.max(np.abs(ratio / common - 1.0)))
