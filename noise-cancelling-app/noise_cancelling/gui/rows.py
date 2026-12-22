"""Turn what the controllers report into the lines of the tone table."""

from __future__ import annotations

WORDS = {
    "waiting": "waiting",
    "start": "listening",
    "unsteady": "too unsteady",
    "probing": "testing speaker",
    "reused": "cancelling",
    "refined": "cancelling",
    "solved": "cancelling",
    "tracking": "cancelling",
    "recalibrate": "starting over",
    "probe_not_visible": "test not heard",
    "clock_changed": "starting over",
    "stale": "waiting",
}


def tone_rows(frequencies: list[float], tones: list[dict]) -> list[tuple[str, str, str, str, str]]:
    """(tone, before, now, quieter by, what is happening) for each tone."""
    return [_row(frequency, tone) for frequency, tone in zip(frequencies, tones, strict=False)]


def _row(frequency_hz: float, tone: dict) -> tuple[str, str, str, str, str]:
    now, reduction = tone["tone_dbfs"], tone["reduction_db"]
    before = None if now is None or reduction is None else now + reduction
    return (
        f"{frequency_hz:.0f} Hz",
        _decibels(before, "dBFS"),
        _decibels(now, "dBFS"),
        _decibels(reduction, "dB"),
        WORDS.get(tone["reason"], tone["reason"]),
    )


def _decibels(value: float | None, unit: str) -> str:
    return "" if value is None else f"{value:.0f} {unit}"
