"""Find the speakers by name and open audio streams to them."""

from __future__ import annotations

import sounddevice as sd


def resolve_output_device(spec: int | str, *, role: str) -> tuple[int, str]:
    """Return the index and name of an output device given by index or name.

    An exact name (ignoring case) wins over a name that only contains the text.
    """
    text = str(spec).strip()
    if not text:
        raise RuntimeError(f"{role} output device spec is empty")
    if text.lstrip("-").isdigit():
        return _by_index(int(text), role)

    try:
        devices = sd.query_devices()
    except Exception as exc:  # pragma: no cover - environment/bootstrap failure
        raise RuntimeError(f"cannot list sound devices to resolve {role} output device {spec!r}") from exc
    outputs = [(i, str(d.get("name") or "")) for i, d in enumerate(devices) if _can_play(d)]
    wanted = text.lower()
    matches = [o for o in outputs if o[1].lower() == wanted] or [o for o in outputs if wanted in o[1].lower()]
    if not matches:
        names = ", ".join(name for _, name in outputs) or "none"
        raise RuntimeError(f"could not resolve {role} output device {spec!r}; outputs available: {names}")
    return matches[0]


def output_device_names() -> list[str]:
    return [str(d.get("name") or "") for d in sd.query_devices() if _can_play(d)]


# Short, for the fast live mode, but not the shortest: Python misses those deadlines, and each miss moves the
# sound by some milliseconds.
STREAMING_LATENCY_SEC = 0.04


def open_output(device: int, sample_rate: int, callback) -> sd.OutputStream:
    return sd.OutputStream(device=device, channels=2, samplerate=sample_rate, dtype="float32", callback=callback,
                           latency=STREAMING_LATENCY_SEC if getattr(callback, "ramp", False) else None)


def resolve_input_device(spec: int | str) -> int:
    """Return the index of an input device given by index or by (part of) its name."""
    text = str(spec).strip()
    if text.isdigit():
        return int(text)
    inputs = [(i, str(d.get("name") or "")) for i, d in enumerate(sd.query_devices())
              if int(d.get("max_input_channels", 0) or 0) > 0]
    wanted = text.lower()
    matches = [o for o in inputs if o[1].lower() == wanted] or [o for o in inputs if wanted and wanted in o[1].lower()]
    if not matches:
        names = ", ".join(name for _, name in inputs) or "none"
        raise RuntimeError(f"no input device {spec!r}; inputs available: {names}")
    return matches[0][0]


def _by_index(index: int, role: str) -> tuple[int, str]:
    device = sd.query_devices(index)
    if not _can_play(device):
        raise RuntimeError(f"{role} output device {index} does not provide output channels")
    return index, str(device.get("name") or f"device {index}")


def _can_play(device) -> bool:
    return int(device.get("max_output_channels", 0) or 0) > 0
