"""How to hold the phone at an ear, drawn. Start at `EarDrawing`.

As in a mirror, which is also what the Mac's camera sees: the user's left ear is on the left. The phone lies on
its side, straight out from the ear, its screen with the marker towards the Mac and its bottom edge, where the
microphone is, at the ear opening.
"""

from __future__ import annotations

import tkinter as tk

WIDE, HIGH = 420, 200
HEAD_X, HEAD_Y, HEAD_W, HEAD_H = WIDE // 2, 100, 55, 78  # the middle, and half the size
EAR_W, EAR_H = 13, 22
PHONE_LONG, PHONE_SHORT = 122, 60
SKIN, LINE, PHONE, SCREEN, MICROPHONE = "#f1d3bd", "#5a4a40", "#2b2b2e", "#ffffff", "#d9480f"


class EarDrawing(tk.Canvas):
    """Shows itself on the "left" and "right" screens, and is gone on the others."""

    def __init__(self, parent, background: str) -> None:
        super().__init__(parent, width=WIDE, height=HIGH, bg=background, highlightthickness=0)

    def draw(self, screen: str) -> None:
        self.delete("all")
        if screen not in ("left", "right"):
            self.pack_forget()
            return
        self.pack()
        self._head()
        self._phone(-1 if screen == "left" else 1)

    def _oval(self, x: float, y: float, w: float, h: float, fill: str, outline: str = LINE) -> None:
        self.create_oval(x - w, y - h, x + w, y + h, fill=fill, outline=outline, width=2)

    def _head(self) -> None:
        for side in (-1, 1):
            self._oval(HEAD_X + side * HEAD_W, HEAD_Y, EAR_W, EAR_H, SKIN)
        self._oval(HEAD_X, HEAD_Y, HEAD_W, HEAD_H, SKIN)
        for side in (-1, 1):
            self._oval(HEAD_X + side * 20, HEAD_Y - 14, 5, 5, LINE)
        self.create_line(HEAD_X, HEAD_Y - 6, HEAD_X - 6, HEAD_Y + 16, HEAD_X + 2, HEAD_Y + 18, fill=LINE, width=2)
        self.create_arc(HEAD_X - 22, HEAD_Y + 14, HEAD_X + 22, HEAD_Y + 46, start=200, extent=140, style="arc",
                        outline=LINE, width=2)

    def _phone(self, side: int) -> None:
        """`side` is -1 for the phone on the left of the picture, 1 for the right."""
        ear = HEAD_X + side * (HEAD_W + EAR_W // 2)

        def box(near: float, far: float, half: float, fill: str) -> None:  # `near` and `far`: out from the ear
            self.create_rectangle(ear + side * near, HEAD_Y - half, ear + side * far, HEAD_Y + half, fill=fill,
                                  outline="")

        box(0, PHONE_LONG, PHONE_SHORT / 2, PHONE)
        box(9, PHONE_LONG - 6, PHONE_SHORT / 2 - 5, SCREEN)
        marker = 36  # near the bottom edge, as the phone's page has it
        box(14, 14 + marker, marker / 2, PHONE)
        box(14 + marker / 3, 14 + 2 * marker / 3, marker / 6, SCREEN)
        self._oval(ear + side * 4, HEAD_Y, 5, 5, MICROPHONE, SCREEN)
