"""Run a setup command and describe how it went."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def run(cmd: list[str], *, timeout_sec: float = 10.0, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=True,
                          cwd=str(cwd) if cwd else None)


def attempt(cmd: list[str], **context: Any) -> dict[str, Any]:
    """Run it, and return {"ok", "detail", ...context} without raising."""
    try:
        result = run(cmd)
    except subprocess.CalledProcessError as exc:
        return {"ok": False, "detail": (exc.stdout or exc.stderr or str(exc)).strip(), **context}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), **context}
    return {"ok": True, "detail": (result.stdout or result.stderr or "ok").strip(), **context}
