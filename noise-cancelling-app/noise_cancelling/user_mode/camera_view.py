"""What the camera sees, with the ears and the phone marked, inside the user's window. Start at `CameraView`.

The picture is drawn by the camera's own process (`see/debug_view.py`), and only taken and shown here, in the
window's process. Neither is the process that makes the sound, so looking cannot stall it.
"""

from __future__ import annotations

import io
import tkinter as tk

from noise_cancelling.window.app import BACKGROUND, FAINT
from noise_cancelling.window.live import CAMERA_LINE, Live

VIEW_WIDTH, VIEW_HEIGHT = 520, 390
EVERY_MS = 100
WAITING = "Waiting for the camera…\nIt takes a few seconds to open."
OFF = "The camera is off this time."
BROKEN = "The camera view didn't work.\nThe rest carries on."


class CameraView(tk.Label):
    """Takes the camera's pictures only while it is open."""

    def __init__(self, parent) -> None:
        super().__init__(parent, bg=BACKGROUND, fg=FAINT, font=("Helvetica", 14))
        self.line = ""  # what the camera printed about where its pictures are
        self.off = False  # this run has no camera
        self.pictures: Live | None = None  # set while open
        self._photo: tk.PhotoImage | None = None
        self._shown: bytes | None = None

    def heard(self, printed: str) -> None:
        """A line the sound side printed."""
        if CAMERA_LINE in printed:
            self.line = printed
            if self.pictures:
                self.pictures.line(printed)

    def forget(self) -> None:
        """A new run has another camera."""
        self.line = ""
        if self.pictures:
            self.open()

    def open(self) -> None:
        self.close()
        self.pictures = Live(server=None)
        self.pictures.line(self.line)
        self._shown = self._photo = None
        self.config(image="", text=OFF if self.off and not self.line else WAITING)
        self._refresh(self.pictures)

    def close(self) -> None:
        if self.pictures:
            self.pictures.close()
            self.pictures = None

    def _refresh(self, pictures: Live) -> None:
        if pictures is not self.pictures:
            return  # closed, or opened anew
        if pictures.picture and pictures.picture != self._shown:
            try:
                self._show(pictures.picture)
            except Exception:
                self.config(image="", text=BROKEN)
                raise  # to the window's log; this view asks for no more pictures
        self.after(EVERY_MS, self._refresh, pictures)

    def _show(self, jpeg: bytes) -> None:
        from PIL import Image  # comes with the camera's requirements, the only time there are pictures

        picture = Image.open(io.BytesIO(jpeg))
        picture.draft("RGB", (VIEW_WIDTH, VIEW_HEIGHT))  # decoded small, which is much less work
        picture = picture.convert("RGB")
        picture.thumbnail((VIEW_WIDTH, VIEW_HEIGHT))
        out = io.BytesIO()
        picture.save(out, format="PPM")
        self._photo, self._shown = tk.PhotoImage(master=self, data=out.getvalue(), format="PPM"), jpeg
        self.config(image=self._photo, text="")
