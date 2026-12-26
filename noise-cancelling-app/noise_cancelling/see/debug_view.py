"""A live page showing what the system sees and hears: the camera picture with the face points, the ears
and the numbers, and the sound levels.

`DebugView` serves it to a browser on this Mac only. A page, not a window, because the camera is
read on a background thread and macOS only lets the main thread open windows. Nothing is saved.
"""

from __future__ import annotations

import json
import os
import threading
import time
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from noise_cancelling.see import face
from noise_cancelling.see.phone_marker import PhoneSeen
from noise_cancelling.see.pose import Viewer, find_ears, fit_pose
from noise_cancelling.see.track import MAX_MISFIT_PX

SHOWN_PER_SEC = 15  # plenty to look at, and leaves the computer for the face finding
# The bars run from -90 to 0 dB below full scale.
PAGE = b"""<!doctype html><meta charset=utf-8><title>What the system sees and hears</title>
<body style="margin:0;background:#111;color:#eee;font:14px monospace">
<table id=levels style="margin:8px"></table>
<p style="margin:8px">To check an ear, turn your head until you can see it: its yellow circle should
sit on the ear opening. A thin grey circle is a guess at the ear the camera cannot see. Distance from the screen
cannot be judged from the picture, and the cancelling only uses how the circles move.</p>
<img src="/stream" style="max-width:100%">
<script>
async function show() {
  const levels = await (await fetch('/levels')).json();
  document.getElementById('levels').innerHTML = Object.entries(levels).map(([name, db]) =>
    `<tr><td>${name}<td><meter min=-90 max=0 high=-6 value=${db ?? -90} style="width:320px"></meter>` +
    `<td>${db === null ? 'no reading' : db.toFixed(0) + ' dBFS'}`).join('');
}
setInterval(() => show().catch(() => {}), 250);
</script>"""
GOOD, BAD, EAR, UNSEEN = (0, 220, 0), (0, 0, 255), (0, 220, 255), (150, 150, 150)  # blue, green, red
NO_FACE = "no face seen: keep all of it in the picture, not too close or turned"
TURNED_AWAY = 0.25  # cosine between an ear's outward side and the way from the camera, above which it is hidden


class DebugView:
    def __init__(self, *, port: int = 0, open_page: bool = True,
                 sound: Callable[[], dict[str, float | None]] | None = None) -> None:
        self.sound = sound or dict  # names and levels in dB below full scale, asked for by the page
        self._latest = b""
        self._shown = 0.0
        self._changed = threading.Condition()
        self._open = True
        self._server = ThreadingHTTPServer(("127.0.0.1", port), _handler(self))
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        print("what the system sees and hears:", self.url, flush=True)
        if open_page and not os.environ.get("NOISE_VIEW_IN_WINDOW"):  # the app's window shows it itself
            webbrowser.open(self.url)

    def update(self, frame: np.ndarray, pixels: np.ndarray | None, viewer: Viewer,
               moved: np.ndarray | None = None, note: str = "", phone: PhoneSeen | None = None) -> None:
        """Show this camera frame (BGR) with what was found in it."""
        import cv2

        now = time.monotonic()
        if now - self._shown < 1.0 / SHOWN_PER_SEC:
            return
        self._shown = now
        ok, jpeg = cv2.imencode(".jpg", draw(frame, pixels, viewer, moved, note, phone))
        if ok:
            with self._changed:
                self._latest = jpeg.tobytes()
                self._changed.notify_all()

    def next_picture(self, last: bytes) -> bytes | None:
        """The newest picture once it differs from `last`; None when the view is closed."""
        with self._changed:
            self._changed.wait_for(lambda: not self._open or self._latest != last, timeout=1.0)
            return self._latest if self._open else None

    def close(self) -> None:
        with self._changed:
            self._open = False
            self._changed.notify_all()
        self._server.shutdown()
        self._server.server_close()


def draw(frame: np.ndarray, pixels: np.ndarray | None, viewer: Viewer, moved: np.ndarray | None = None,
         note: str = "", phone: PhoneSeen | None = None) -> np.ndarray:
    """The frame mirrored like a selfie, with face points, ears and numbers on it."""
    import cv2

    picture = frame.copy()
    lines, places = ([NO_FACE], []) if pixels is None else _mark_face(picture, pixels, viewer)
    if phone is not None:
        cv2.polylines(picture, [phone.corners.astype(int)], True, GOOD, 2)
        cv2.circle(picture, tuple(int(v) for v in phone.microphone_px), 9, EAR, -1)
    if moved is not None:
        x, y, z = np.asarray(moved) * 100.0
        lines.append(f"moved since start: {x:+.1f} right, {y:+.1f} to screen, {z:+.1f} up (cm)")
    if note:
        lines.append(note)
    picture = cv2.flip(picture, 1)
    for name, (x, y) in zip("LR", places, strict=False):
        _write(picture, name, (int(picture.shape[1] - 1 - x) + 12, int(y)))
    for row, line in enumerate(lines):
        _write(picture, line, (16, 32 + 30 * row))
    return picture


def sound_levels(mac=None, phone=None) -> dict[str, float | None]:
    """The latest levels of a `MacAudio` and a `Phone`, for `DebugView.sound`."""
    levels: dict[str, float | None] = {}
    if mac is not None:
        names = ("MacBook microphone", "left speaker", "right speaker")
        levels = dict(zip(names, mac.level_dbfs, strict=True))
    if phone is not None:
        try:
            meter = phone.mic_meter()
        except (OSError, ValueError):
            meter = {}
        levels["phone microphone"] = meter.get("rms_dbfs") if meter.get("ok") else None
    return levels


def _mark_face(picture: np.ndarray, pixels: np.ndarray, viewer: Viewer) -> tuple[list[str], np.ndarray]:
    """Draw the face points and ears, and say where the ears are. Returns where they are in the picture too."""
    import cv2

    ears = find_ears(pixels, viewer)
    fits = ears.misfit_px <= MAX_MISFIT_PX
    for x, y in pixels:
        cv2.circle(picture, (int(x), int(y)), 3, GOOD if fits else BAD, -1)
    both = np.array([ears.left, ears.right])
    places = viewer.camera.pixels(viewer.mount.to_camera(both))
    for (x, y), hidden in zip(places, hidden_ears(pixels, viewer), strict=True):
        cv2.circle(picture, (int(x), int(y)), 9, UNSEEN if hidden else EAR, 1 if hidden else 2)
    lines = [f"{name}: {x:+.1f} right, {y:+.1f} to screen, {z:+.1f} up (cm)"
             for name, (x, y, z) in zip(("left ear ", "right ear"), both * 100.0, strict=True)]
    lines.append(f"fit: {ears.misfit_px:.1f} px" + ("" if fits else " (too poor, not used)"))
    return lines, places


def hidden_ears(pixels: np.ndarray, viewer: Viewer) -> list[bool]:
    """Whether the head is turned so that the left, and the right, ear face away from the camera."""
    pose = fit_pose(pixels, viewer)
    places = pose.apply(face.EARS * viewer.face_scale)
    outward = np.array([pose.turn[:, 0], -pose.turn[:, 0]])  # face x points to the person's left
    return [float(side @ place) / float(np.linalg.norm(place)) > TURNED_AWAY
            for side, place in zip(outward, places, strict=True)]


def _write(picture: np.ndarray, words: str, at: tuple[int, int]) -> None:
    import cv2

    # A dark edge, readable on anything. Made by shifting the same letters: some OpenCV versions
    # space thicker letters wider, so a thicker copy underneath does not line up.
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)):
        colour = (255, 255, 255) if (dx, dy) == (0, 0) else (0, 0, 0)
        cv2.putText(picture, words, (at[0] + dx, at[1] + dy), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 1, cv2.LINE_AA)


def _handler(view: DebugView) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            host = self.headers.get("Host", "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost"):  # no other site may read the camera through the browser
                self.send_error(403)
            elif self.path == "/":
                self._send("text/html", PAGE)
            elif self.path == "/levels":
                self._send("application/json", json.dumps(view.sound()).encode())
            elif self.path == "/stream":
                self._stream()
            else:
                self.send_error(404)

        def log_message(self, *args: object) -> None:
            pass

        def _send(self, kind: str, body: bytes) -> None:
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _stream(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=picture")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            last = b""
            try:
                while (picture := view.next_picture(last)) is not None:
                    if picture != last:
                        self.wfile.write(b"--picture\r\nContent-Type: image/jpeg\r\n\r\n" + picture + b"\r\n")
                    last = picture
            except (BrokenPipeError, ConnectionResetError):
                pass  # the page was closed

    return Handler
