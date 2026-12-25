"""One short file per run that says how far it got and why it ended: `summary.txt`.

Start at `write_summary`. Everything in it comes from `events.jsonl` and `report.json`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from noise_cancelling.first_run.ear_check import tones_in_words
from noise_cancelling.first_run.session_log import read_events

SHOWN = ("prompt", "answer", "say", "problem", "spoiled", "volume", "audio_slip", "audio_status",
         "find_tones", "runaway")


def write_summary(folder: Path, report: dict) -> None:
    lines = [f"status: {status(report)}", f"ended because: {report.get('stopped') or 'it finished'}"]
    for side in report.get("ears", []):
        goal = f", {side['goal']}" if "goal" in side else ""
        lines.append(f"{side['side']} ear: {side['reduction_db']:.1f} dB quieter{goal}")
        if "weighted_db" in side:
            lines.append(f"  {tones_in_words(side)}")
    heard = report.get("listening")
    if heard and heard["of"]:
        lines.append(f"listening test: {heard['right']} of {heard['of']} right (guessing does as well "
                     f"{heard['chance_of_guessing_as_well']:.0%} of the time)")
        lines += [f"  round {i}: {r['played']}, you said {r['said']}" for i, r in enumerate(heard["rounds"], 1)]
    lines.append("")
    lines += [_line(event) for event in read_events(folder) if event["kind"] in SHOWN]
    (folder / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def status(report: dict) -> str:
    return "complete" if report.get("ears") and not report.get("stopped") else "partial"


def _line(event: dict) -> str:
    at = datetime.fromtimestamp(event["wall_sec"], UTC).strftime("%H:%M:%S")
    values = ", ".join(f"{k}={v}" for k, v in event.items() if k not in ("kind", "wall_sec"))
    return f"{at} {event['kind']}: {values}"
