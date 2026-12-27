#!/usr/bin/env python3
"""Does the by-ear anti-tone keep its timing? Press again what was pressed in a saved run. Start at `replay`.

    python scripts/by_ear_timing.py runs/user/<time>/report.json             # plays sound
    python scripts/by_ear_timing.py runs/user/<time>/report.json --rehearse  # a made-up room, silent

The slider moves, answers and off/on of that run are given at the same moments to the app's by-ear mode, with the
noise on. Then every retiming of more than 30 degrees from one second to the next is listed, and a RESULT line
says whether it stayed steady and on. It says nothing about what ears hear.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.keys import TOGGLE  # noqa: E402
from noise_cancelling.user_mode.by_ear_screens import QuietByEar  # noqa: E402

JUMP_DEG, AFTER_SEC = 30.0, 10.0  # a jump this large counts; listen this long after the last press


def lines_from(history: list[dict]) -> list[tuple[float, str]]:
    """The saved run's presses as (seconds after the first setting played, what the window said)."""
    began = next(e["t"] for e in history if e["kind"] == "slides")
    said = {"off": lambda e: TOGGLE, "on": lambda e: TOGGLE, "answer": lambda e: "y", "wider": lambda e: "w",
            "blind": lambda e: "w", "quieter": lambda e: "y" if e["yes"] else "n",
            "slid": lambda e: f"v {e['position']}"}
    return [(e["t"] - began, said[e["kind"]](e)) for e in history if e["kind"] in said]


def jumps(history: list[dict]) -> list[tuple[float, float]]:
    """(seconds into the run, degrees) of each large retiming between two readings of the followed timing."""
    followed = [e for e in history if e["kind"] == "followed"]
    moves = [(after["t"] - followed[0]["t"], (after["phase_deg"] - before["phase_deg"] + 180) % 360 - 180)
             for before, after in zip(followed, followed[1:], strict=False)]
    return [(round(t, 1), round(by)) for t, by in moves if abs(by) > JUMP_DEG]


def replay(rig, presses: list[tuple[float, str]], clock) -> tuple[str, list[dict]]:
    """Run the by-ear mode, giving it the presses when they are due. The RESULT line and the run's history."""
    waiting = list(presses)
    began: list[float] = []

    def read() -> str | None:
        if not began:
            began.append(clock())
        since = clock() - began[0]
        if waiting and since >= waiting[0][0]:
            return waiting.pop(0)[1]
        return "q" if not waiting and since >= (presses[-1][0] if presses else 0) + AFTER_SEC else None

    session = QuietByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: print(words, flush=True),
                         show=lambda screen: None, clock=clock)
    session.run()
    found = jumps(session.history)
    if session.why:
        return f"RESULT: FAIL it turned itself off: {session.why}", session.history
    if found:
        return f"RESULT: FAIL retimed {len(found)} times (seconds, degrees): {found}", session.history
    if waiting:
        return f"RESULT: FAIL stopped with {len(waiting)} presses left", session.history
    return "RESULT: PASS steady and on throughout", session.history


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="report.json of a by-ear run of the app")
    parser.add_argument("--rehearse", action="store_true", help="a made-up room, no sound")
    args = parser.parse_args(argv)
    presses = lines_from(json.loads(args.report.read_text())["by_ear"])
    if args.rehearse:
        from noise_cancelling.first_run.rehearsal import SimulatedRig

        rig = SimulatedRig()
        print(replay(rig, presses, lambda: rig.now)[0])
        return
    result, history = _on_the_mac(presses)
    log = SessionLog.new(APP_ROOT / "runs" / "by-ear-timing")
    log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "result": result, "by_ear": history})
    print("saved", log.folder / "report.json", flush=True)
    print(result, flush=True)


def _on_the_mac(presses: list[tuple[float, str]]) -> tuple[str, list[dict]]:
    import time

    from noise_cancelling.ear_rig import Rig
    from noise_cancelling.play.closing import close_or_exit
    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
    from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
    from noise_cancelling.play.players import ToneSet
    from noise_cancelling.testbed.mac_audio import (
        ensure_macos_output_volume,
        lower_output_volume,
        route_macos_output,
    )

    speakers = "MacBook Pro Speakers"
    route_macos_output(speakers)
    lower_output_volume(70)  # the app's own volume; first, so that a louder Mac stops the run
    ensure_macos_output_volume(70)
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    stream = mac.open(resolve_input_device("MacBook Pro Microphone"), resolve_output_device(speakers, role="anti")[0])
    try:
        stream.start()
        return replay(Rig(mac, None), presses, time.monotonic)
    finally:
        close_or_exit(stream.stop, stream.close)


if __name__ == "__main__":
    main()
