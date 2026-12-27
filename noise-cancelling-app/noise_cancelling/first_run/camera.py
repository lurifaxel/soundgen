"""Watch the head through the whole session and log what is seen.

Every frame's face points go into the log, so ear positions can be worked out again later with
other settings. Video is written only when asked for: it shows the user's face.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.see.calibrate import calibrate
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.debug_view import DebugView
from noise_cancelling.see.detect import FaceFinder
from noise_cancelling.see.phone_marker import PhoneSeen, find_phone
from noise_cancelling.see.pose import Viewer, find_ears
from noise_cancelling.see.track import MAX_MISFIT_PX, START_FRAMES

LOST_SEC = 1.0  # without a usable face for this long, where the head is is not known
# Where the head is about to be (`HeadPosition.ahead`): a straight line through the latest sightings, carried on.
# Chosen on axel's three runs of 2026-12-26 (`docs/experiments`, 2026-12-27 reacting to the head faster).
FIT_SEC, LEAD_SEC = 0.3, 0.2
STILL_M_S, FARTHEST_M = 0.04, 0.04  # slower than this is mostly jitter; and never carried on further than this
EARS_KEPT_SEC = 10.0  # a phone at the ear can hide the face: the ears are taken to be where they last were


class HeadPosition:
    """Where the ears are now against where they were first seen."""

    def __init__(self) -> None:
        self._recent: list[np.ndarray] = []
        self._times: list[float] = []  # of each of them
        self._start: np.ndarray | None = None
        self._seen = 0.0

    def add(self, now: float, ears: np.ndarray) -> None:
        """Note one sighting: a row for each ear, in metres."""
        if now - self._seen > LOST_SEC:
            self._recent, self._times = [], []
        self._seen = now
        self._times = [*self._times[-(START_FRAMES - 1) :], now]
        self._recent = [*self._recent[-(START_FRAMES - 1) :], ears]
        if self._start is None and len(self._recent) == START_FRAMES:
            self._start = np.median(self._recent, axis=0)

    def moved(self, now: float) -> float | None:
        """How far each ear has moved, averaged, in metres. None when the face is not in view."""
        shift = self._shift(now)
        # Each ear's distance first: a turning head moves the ears in opposite directions.
        return None if shift is None else float(np.linalg.norm(shift, axis=1).mean())

    def offset(self, now: float) -> np.ndarray | None:
        """Which way the middle of the two ears has moved: right, towards the screen, up."""
        shift = self._shift(now)
        return None if shift is None else shift.mean(axis=0)

    def ahead(self, now: float) -> np.ndarray | None:
        """As `offset`, but where the head is about to be: `offset` is a median, which trails a moving head by half
        a second or more. For aiming; `offset` is steadier, for noting a place that is being held."""
        if self._start is None or now - self._seen > LOST_SEC:
            return None
        lately = [i for i, at in enumerate(self._times) if at >= self._seen - FIT_SEC]
        if len(lately) < 3:
            return np.median(self._recent[-3:], axis=0).mean(axis=0) - self._start.mean(axis=0)
        after = np.array([self._times[i] - self._seen for i in lately])
        places = np.array([self._recent[i].mean(axis=0) for i in lately])
        place, speed = np.linalg.lstsq(np.column_stack([np.ones_like(after), after]), places, rcond=None)[0]
        fast = float(np.sum(speed**2))
        step = speed * (now - self._seen + LEAD_SEC) * fast / (fast + STILL_M_S**2)
        step *= min(1.0, FARTHEST_M / max(float(np.linalg.norm(step)), 1e-12))
        return place + step - self._start.mean(axis=0)

    def _shift(self, now: float) -> np.ndarray | None:
        if self._start is None or now - self._seen > LOST_SEC:
            return None
        return np.median(self._recent, axis=0) - self._start


class HeadWatch:
    def __init__(self, log: SessionLog, *, index: int = 0, lid_deg: float = 110.0, hfov_deg: float = 65.0,
                 video: Path | None = None, view: DebugView | None = None, every_sec: float = 0.0) -> None:
        import cv2

        self._cv2 = cv2
        self._capture = cv2.VideoCapture(index)
        if not self._capture.isOpened():
            raise RuntimeError(f"cannot open camera {index}")
        size = (int(self._capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(self._capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        self.setup = {"camera": index, "frame": size, "hfov_deg": hfov_deg, "lid_deg": lid_deg,
                      "video": video is not None}
        self._viewer = Viewer(Camera.from_field_of_view(*size, hfov_deg), Mount(lid_deg))
        self._video = None
        if video is not None:
            self._video = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 15.0, size)
        self._log = log
        self._every_sec = every_sec  # frames closer together than this are read and dropped
        self._view = view  # shows what is seen, if asked for
        self._finder = FaceFinder()
        self._uncalibrated = self._viewer
        self._distance_m: float | None = None
        self._calibrating: list[np.ndarray] | None = None  # frames being gathered to size the face
        self._position = HeadPosition()
        self._lock = threading.Lock()
        self._ears: tuple[float, np.ndarray] | None = None  # when last seen, and where
        self._phone: tuple[float, PhoneSeen] | None = None
        self.phone_ever_seen = False
        self._running = True
        self._thread = threading.Thread(target=self._watch, daemon=True)
        self._thread.start()

    def use_distance(self, distance_m: float) -> None:
        """The measured distance from the camera to the bridge of the nose, for the next `restart`."""
        self._distance_m = distance_m

    def restart(self) -> None:
        """Take where the head is from now on as the place to measure movement from.

        With a measured distance, the face's size is first learned from the next frames.
        """
        with self._lock:
            self._position = HeadPosition()
            if self._distance_m is not None:
                self._calibrating = []

    def moved(self) -> float | None:
        """How far the ears are from where they were first seen, in metres."""
        with self._lock:
            return self._position.moved(time.monotonic())

    def offset(self) -> np.ndarray | None:
        """Which way the head has moved, for re-aiming."""
        with self._lock:
            return self._position.offset(time.monotonic())

    def ahead(self) -> np.ndarray | None:
        """Which way the head is about to have moved, for aiming (`HeadPosition.ahead`)."""
        with self._lock:
            return self._position.ahead(time.monotonic())

    def middle(self) -> np.ndarray | None:
        """Where the middle of the two ears is now, or was lately. None without a face."""
        with self._lock:
            if self._ears is None or time.monotonic() - self._ears[0] > LOST_SEC:
                return None
            return self._ears[1].mean(axis=0)

    def phone_from_ear(self, side: int) -> np.ndarray | None:
        """From the left (0) or right (1) ear to the phone's microphone. None if either is not in view."""
        now = time.monotonic()
        with self._lock:
            if self._phone is None or now - self._phone[0] > LOST_SEC:
                return None
            if self._ears is None or now - self._ears[0] > EARS_KEPT_SEC:
                return None
            return self._phone[1].microphone - self._ears[1][side]

    def phone_to_ear(self, side: int) -> float | None:
        """How far that is, in metres."""
        away = self.phone_from_ear(side)
        return None if away is None else float(np.linalg.norm(away))

    def close(self) -> None:
        self._running = False
        self._thread.join(timeout=5)
        self._capture.release()
        self._finder.close()
        if self._video is not None:
            self._video.release()

    def _watch(self) -> None:
        try:
            self._frames()
        except Exception as problem:  # the thread would end without a word in the log
            self._log.event("camera_failed", why=f"{type(problem).__name__}: {problem}")
            raise

    def _frames(self) -> None:
        self._log.event("camera_opened", **self.setup)
        began = time.monotonic()
        looked = -self._every_sec
        while self._running:
            ok, frame = self._capture.read()
            if not ok:
                self._log.event("camera_stopped")
                return
            elapsed = time.monotonic() - began
            if self._video is not None:
                self._video.write(frame)
            if elapsed - looked < self._every_sec:
                continue
            looked = elapsed
            pixels = self._finder.find(self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2RGB), int(elapsed * 1000))
            self._note(elapsed, pixels)
            self._look_for_phone(elapsed, frame)
            if self._view is not None:
                self._show(frame, pixels)

    def _look_for_phone(self, elapsed: float, frame: np.ndarray) -> None:
        seen = find_phone(self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2GRAY), self._uncalibrated)
        if seen is None:
            return
        self._log.event("phone_seen", camera_sec=elapsed, microphone=seen.microphone)
        with self._lock:
            self._phone, self.phone_ever_seen = (time.monotonic(), seen), True

    def _show(self, frame: np.ndarray, pixels: np.ndarray | None) -> None:
        near = [self.phone_to_ear(side) for side in (0, 1)]
        with self._lock:
            phone = self._phone[1] if self._phone and time.monotonic() - self._phone[0] <= LOST_SEC else None
            moved = self._position.offset(time.monotonic())
            sizing = self._calibrating is not None
        note = "sizing the face" if sizing else ""
        if None not in near:
            note = f"phone: {near[0] * 100:.0f} cm from left ear, {near[1] * 100:.0f} cm from right"
        self._view.update(frame, pixels, self._viewer, moved, note, phone)

    def _size_face(self, pixels: np.ndarray) -> None:
        with self._lock:
            gathered = self._calibrating
            gathered.append(pixels)
            if len(gathered) < START_FRAMES:
                return
            self._viewer = calibrate(np.median(gathered, axis=0), self._uncalibrated, distance_m=self._distance_m)
            self._calibrating = None
            self._position = HeadPosition()
        self._log.event("face_sized", distance_m=self._distance_m, face_scale=self._viewer.face_scale)

    def _note(self, elapsed: float, pixels: np.ndarray | None) -> None:
        if pixels is not None and self._calibrating is not None:
            self._size_face(pixels)
        ears = None if pixels is None else find_ears(pixels, self._viewer)
        if ears is None or ears.misfit_px > MAX_MISFIT_PX:
            self._log.event("face", camera_sec=elapsed, points=pixels)
            return
        both = np.array([ears.left, ears.right])
        self._log.event("face", camera_sec=elapsed, points=pixels, ears=both)
        with self._lock:
            self._ears = (time.monotonic(), both)
            if self._calibrating is None:
                self._position.add(time.monotonic(), both)
