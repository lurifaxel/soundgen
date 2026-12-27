"""Did an always-on run do its job? Start at `verdict`.

Read from the run's own history, so that a run nobody watched can be checked. PASS: the hum was taken and played
against soon, stayed played, and nothing went wrong. It says nothing about the ears: nothing there is measured.
"""

from __future__ import annotations

BY_SEC = 30.0  # playing by then
STAYS = 0.8  # of the seconds after that
NEAR_HZ = 2.0
TROUBLE = {"gap": "sound was lost", "spoiled": "the sound stalled or the volume changed",
           "listened alone": "it seemed to grow and was silenced"}


def verdict(history: list[dict], expect_hz: float | None = None, stopped: str = "") -> tuple[str, dict]:
    """The line to print last, "RESULT: PASS ..." or "RESULT: FAIL ...", and the same for the report."""
    seconds = [e for e in history if e["kind"] == "second"]

    def playing(e: dict) -> list[dict]:
        return [t for t in e["tones"] if t["command"] and (expect_hz is None or abs(t["hz"] - expect_hz) <= NEAR_HZ)]

    taken = next((e["t"] for e in seconds if e["tones"]), None)
    first = next((i for i, e in enumerate(seconds) if playing(e)), None)
    found = {"taken_sec": taken, "played_sec": None, "hz": None, "expected_db": None, "share_played": 0.0,
             "troubles": sorted({why for kind, why in TROUBLE.items() if any(e["kind"] == kind for e in history)})}
    if first is not None:
        after = seconds[first:]
        last = next(playing(e)[0] for e in reversed(after) if playing(e))
        found |= {"played_sec": seconds[first]["t"], "hz": last["hz"], "expected_db": last["expected_db"],
                  "share_played": sum(bool(playing(e)) for e in after) / len(after)}
    why = list(found["troubles"])
    if stopped:
        why.append("the safety stop ended it")
    if first is None:
        tone = "no tone" if expect_hz is None else f"no tone at {expect_hz:.0f} Hz"
        why.insert(0, f"{tone} was played against" + (" (none was even taken)" if taken is None else ""))
    elif found["played_sec"] > BY_SEC:
        why.append(f"playing only after {found['played_sec']:.0f} s")
    elif found["share_played"] < STAYS:
        why.append(f"played only {found['share_played']:.0%} of the time")
    found["passed"] = not why
    if why:
        return f"RESULT: FAIL: {'; '.join(why)}", found
    return (f"RESULT: PASS: {found['hz']:.1f} Hz played from {found['played_sec']:.0f} s, predicted "
            f"{found['expected_db']:.0f} dB (not measured at the ears)"), found
