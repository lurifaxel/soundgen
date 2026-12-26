"""The run as a process of its own: its output and events come in, typed lines and Stop go out."""

from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import threading
import time
from pathlib import Path

from noise_cancelling.paths import APP_ROOT

FOLDER_LINE = "It stays in "  # first_run.py says where the run is kept
KILL_AFTER_SEC = 5.0  # if Stop has not ended the run by then. Ending the process ends its sound
DEFAULT_OPTIONS = ["--no-camera", "--max-tones", "1"]  # a normal live run


def run_options(options: list[str]) -> list[str]:
    """The usual options, then yours, which win. The camera is on with `--ears` or several head positions,
    and then its picture, with the ears it tracks, shows in the window."""
    given = " ".join(options)
    camera = "--ears" in options or any(f"--positions{by}{n}" in given for by in " =" for n in (3, 4, 5))
    defaults = [word for word in DEFAULT_OPTIONS if not (camera and word == "--no-camera")]
    return [*defaults, *(["--debug"] if camera else []), *(word for word in options if word != "--ears")]


HUMS = APP_ROOT / "runs" / "hums"  # recorded hums to play as the noise, made by make_hum_loop.py
ROOM = "the room's own noise"


def noise_choices(folder: Path = HUMS) -> list[str]:
    """What Live mode can cancel: the room as it is, or a recording played on the second speaker."""
    return [ROOM, *sorted(path.name for path in folder.glob("*.wav"))]


def noise_options(choice: str, folder: Path = HUMS) -> list[str]:
    return [] if choice == ROOM else ["--source-wav", str(folder / choice)]


class Run:
    def __init__(self, command: list[str]) -> None:
        self.folder: Path | None = None
        self.stopping_since: float | None = None
        self._read = 0  # how much of events.jsonl has been taken
        self._lines: queue.Queue[str] = queue.Queue()
        self.process = subprocess.Popen(command, cwd=APP_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, bufsize=1,
                                        env={**os.environ, "PYTHONUNBUFFERED": "1"})
        self._reader = threading.Thread(target=self._collect, daemon=True)
        self._reader.start()

    def _collect(self) -> None:
        for line in self.process.stdout:
            self._lines.put(line.rstrip("\n"))

    def output(self) -> list[str]:
        """What it has printed since last asked."""
        found = []
        while not self._lines.empty():
            line = self._lines.get()
            if FOLDER_LINE in line:
                self.folder = Path(line.split(FOLDER_LINE, 1)[1].strip())
            found.append(line)
        return found

    def events(self) -> list[dict]:
        """The whole lines added to events.jsonl since last asked."""
        path = self.folder and self.folder / "events.jsonl"
        if not path or not path.exists():
            return []
        with path.open("rb") as file:
            file.seek(self._read)
            new = file.read()
        whole = new[: new.rfind(b"\n") + 1]
        self._read += len(whole)
        return [json.loads(line) for line in whole.splitlines()]

    def send(self, line: str) -> None:
        try:
            self.process.stdin.write(line + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError):
            pass  # it has ended, which `running` will show

    def stop(self) -> None:
        """As Ctrl-C in the terminal. Kill it if that is not enough."""
        if not self.running():
            return
        if self.stopping_since is None:
            self.stopping_since = time.monotonic()
            self.process.send_signal(signal.SIGINT)
        else:
            self.process.kill()

    def overdue(self) -> None:
        if self.stopping_since is not None and time.monotonic() - self.stopping_since > KILL_AFTER_SEC:
            self.process.kill()

    def running(self) -> bool:
        return self.process.poll() is None

    def ended(self) -> bool:
        """Over, and all it printed has arrived."""
        return not self.running() and not self._reader.is_alive()

    def why_stopped(self) -> str:
        """Why the run did not reach its end, "" if it did."""
        report = self.folder and self.folder / "report.json"
        if report and report.exists():
            stopped = str(json.loads(report.read_text(encoding="utf-8")).get("stopped", ""))
            if stopped:
                return "Stopped by you." if stopped in ("interrupted", "KeyboardInterrupt", "q") else stopped
        if self.stopping_since is not None:
            return "Stopped by you."
        return "" if self.process.returncode == 0 else "The run ended with an error. See the details below."
