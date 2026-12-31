"""The phone's sound as it arrives, and the spots saved from it. Start at `Hunt`.

Only the last seconds are kept, in memory. A spot is written when asked for: a short recording and what was heard,
in `home-recordings/`, which is not in git and not backed up anywhere.
"""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.hunt.hums import VERDICT_SEC, heard_now, judge, look
from noise_cancelling.hunt.preview import preview

SPOT_SEC = 10.0
LOOK_EVERY_SEC = 0.4


class Hunt:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.lock = threading.Lock()
        self.clock, self.rate, self.next = "", 48000, 0
        self.samples = np.zeros(0, dtype=np.float32)
        self.recording: tuple[str, list[np.ndarray]] | None = None
        self.said = ""  # about the last recording asked for
        self.seen = look(self.samples, self.rate)
        self.looked = 0.0

    def hear(self, clock: str, rate: int, start: int, block: np.ndarray) -> dict:
        """Take the next block in, and say what there is to show."""
        with self.lock:
            if (clock, rate, start) != (self.clock, self.rate, self.next):  # a restart, or a lost block
                if self.recording and self.clock:
                    self.recording, self.said = None, "The recording broke off. Save the spot again."
                self.clock, self.rate, self.samples = clock, rate, self.samples[:0]
            self.next = start + block.size
            self.samples = np.concatenate([self.samples, block])[-int(VERDICT_SEC * rate):]
            if self.recording:
                self._record(block)
            if time.monotonic() - self.looked >= LOOK_EVERY_SEC:
                self.looked, self.seen = time.monotonic(), look(self.samples, rate)
            return self._shown()

    def save(self, name: str) -> dict:
        """Record the next ten seconds as this spot."""
        with self.lock:
            name = " ".join(name.split())[:40] or "spot"
            self.recording, self.said = (name, []), ""
            return self._shown()

    def saved(self) -> list[dict]:
        paths = sorted(self.folder.glob("*/spot.json"))
        found = [{**json.loads(path.read_text()), "id": path.parent.name} for path in paths]
        return [{"id": s["id"], "name": s["name"], "level": s["verdict"]["level"]} for s in found]

    def preview(self, spot: str) -> dict:
        """The simulated before and after of a saved spot, named by its folder. Takes a few seconds."""
        found = {path.parent.name: path.parent for path in self.folder.glob("*/spot.json")}
        (wav,) = found[spot].glob("*.wav")
        rate, samples = wavfile.read(wav)
        return preview(samples, rate)

    def _record(self, block: np.ndarray) -> None:
        name, blocks = self.recording
        blocks.append(block)
        if sum(b.size for b in blocks) >= SPOT_SEC * self.rate:
            self._write(name, np.concatenate(blocks)[: int(SPOT_SEC * self.rate)])
            self.recording, self.said = None, f"Saved “{name}”."

    def _write(self, name: str, samples: np.ndarray) -> None:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        slug = re.sub(r"[^\w-]+", "-", name.lower()).strip("-") or "spot"
        folder = self.folder / f"{stamp}_{slug}"
        folder.mkdir(parents=True, exist_ok=True)
        wavfile.write(folder / f"{slug}.wav", self.rate, samples.astype(np.float32))
        spot = {"name": name, "saved": stamp, "verdict": judge(samples, self.rate),
                "tones": heard_now(samples, self.rate)}
        (folder / "spot.json").write_text(json.dumps(spot, indent=1))

    def _shown(self) -> dict:
        left = None
        if self.recording:
            left = max(0.0, SPOT_SEC - sum(b.size for b in self.recording[1]) / self.rate)
        return {**self.seen, "recording": None if left is None else {"name": self.recording[0], "left": round(left)},
                "said": self.said, "spots": self.saved()}
