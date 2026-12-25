"""Every ear hold of a saved run, worked out again with today's code. Start at `holds`.

    python -m noise_cancelling.first_run.holds runs/sessions/<folder> [<folder> ...]

Reads only `events.jsonl`, so it is quick and makes no sound. For each hold it prints what the run
measured: which ear, at what volume, how much the readings leave unexplained now (`misfit`, a
hold passes at 0.3 or less), how loud the speakers can get against the noise there (`reach`), and
the residual of each window, to show whether one window or all of them are off.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.session_log import encode, read_events
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS, TURNS, Readings, measure_ear, measure_reference

CAP = 0.06  # per speaker and tone, as `--max-anti-amplitude`


def holds(folder: Path) -> list[dict]:
    walk = _Walk(list(read_events(folder)))
    for index, event in enumerate(walk.events):
        walk.note(index, event)
    return walk.found


class _Walk:
    """Goes through a run's events, gathering readings into speaker tests and holds."""

    def __init__(self, events: list[dict]) -> None:
        self.events = events
        self.found, self.references, self.speakers, self.mine = [], None, [], []
        self.side, self.volume, self.play = "?", None, None

    def note(self, index: int, event: dict) -> None:
        kind = event["kind"]
        answered = self.play is not None and "error" not in event
        if kind in ("prompt", "answer", "volume", "turn_up"):
            self._note_setting(kind, event)
        elif kind == "play":
            self.play = event
        elif kind == "phone_tones" and answered:
            self._note_hold_window(index, event)
        elif kind == "mac_tones" and answered:
            self._note_speaker_window(event)

    def _note_setting(self, kind: str, event: dict) -> None:
        if kind == "volume":
            self.volume = event.get("percent")
        elif kind != "turn_up":
            if kind == "prompt":
                self.mine = []  # a hold is read under one prompt: readings left from an ear check are not one
            words = event.get("words") or event.get("prompt") or ""
            self.side = "left" if "LEFT" in words else "right" if "RIGHT" in words else self.side
        elif event.get("turned"):
            self.volume = event["turned"][1]

    def _note_hold_window(self, index: int, event: dict) -> None:
        mac = next((e for e in self.events[index + 1 :] if e["kind"] == "mac_tones"), None)
        if mac is None:  # the run was cut off between the two readings
            return
        self.mine.append((self.play, event, mac))
        self.play, self.speakers = None, []
        if len(self.mine) == len(TURNS) and self.references is not None:
            self.found.append({"side": self.side, "volume": self.volume, "at": _clock(event),
                               **_hold(self.mine, self.references)})
            self.mine = []

    def _note_speaker_window(self, event: dict) -> None:
        self.speakers = [*self.speakers, (self.play, event)][-len(REFERENCE_TURNS) :]
        self.play = None
        if _is_speaker_test(self.speakers):
            probe = _probe_level(self.speakers)
            if self.references is None or 2 / 3 < probe / self.references[1] < 1.5:  # not the test at another level
                self.references = (_references(self.speakers), probe)
            self.speakers, self.mine = [], []


def _is_speaker_test(windows: list) -> bool:
    """Do these windows have the speakers on and off as the speaker test does? Other readings do not."""
    if len(windows) < len(REFERENCE_TURNS):
        return False
    playing = [tuple(np.abs(np.asarray(play["commands"])).max(axis=0) > 0) for play, _ in windows]
    return playing == [tuple(bool(part) for part in turn) for turn in REFERENCE_TURNS]


def _probe_level(windows: list) -> float:
    return float(max(np.abs(np.asarray(play["commands"])).max() for play, _ in windows))


def _references(windows: list) -> list:
    times = np.array([mac["time_sec"] for _, mac in windows])
    heard = np.array([mac["phasors"] for _, mac in windows])
    commands = np.array([play["commands"] for play, _ in windows])
    return [replace(measure_reference(Readings(times, heard[:, i], commands[:, i])), drift=0.0)
            for i in range(heard.shape[1])]


def _hold(windows: list, references: tuple) -> dict:
    times = np.array([phone["time_sec"] for _, phone, _ in windows])
    at_phone = np.array([phone["phasors"] for _, phone, _ in windows])
    at_mac = np.array([mac["phasors"] for _, _, mac in windows])
    commands = np.array([play["commands"] for play, _, _ in windows])
    tones = []
    for i, reference in enumerate(references[0]):
        phone = Readings(times, at_phone[:, i], commands[:, i])
        ear = measure_ear(phone, at_mac[:, i], reference)
        noise = abs(ear.noise) * float(np.median(ear.at_mac))
        tones.append({"misfit": ear.misfit, "reach": float(np.abs(ear.paths).sum()) * CAP / max(noise, 1e-12),
                      "phone_levels": np.abs(at_phone[:, i]).round(6).tolist(),
                      "mac_levels": np.abs(at_mac[:, i]).round(6).tolist()})
    raw = {"times": times.round(3).tolist(), "commands": encode(commands.round(5)),
           "phone": encode(at_phone.round(7)), "mac": encode(at_mac.round(7))}
    return {"misfit": max(t["misfit"] for t in tones), "tones": tones, "windows": raw,
            "speakers": encode([reference.paths.round(7) for reference in references[0]])}


def _clock(event: dict) -> str:
    return datetime.fromtimestamp(event["wall_sec"], UTC).strftime("%H:%M:%S")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--dump", action="store_true", help="print each hold's readings as one line of JSON")
    args = parser.parse_args()
    for folder in args.folders:
        print(folder.name)
        for hold in holds(folder):
            if args.dump:
                keep = ("at", "side", "volume", "windows", "speakers")
                print(json.dumps({name: hold[name] for name in keep}, separators=(",", ":")))
                continue
            print(f"  {hold['at']} {hold['side']:5} volume={hold['volume']} misfit={hold['misfit']:.2f}")
            for tone in hold["tones"]:
                print(f"      reach={tone['reach']:.2f} phone={tone['phone_levels']} mac={tone['mac_levels']}")


if __name__ == "__main__":
    main()
