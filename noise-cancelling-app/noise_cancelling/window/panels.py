"""The live side of the window: the camera's ear tracking, the desk, and the last minute. Start at `Panels`."""

from __future__ import annotations

import io
import tkinter as tk

from noise_cancelling.window.live import HISTORY_SEC, Live, Moment

WIDTH, CAMERA_HEIGHT, DESK_HEIGHT, LINE_HEIGHT = 520, 270, 200, 120
BACKGROUND, INK, FAINT, CARD, GREY, GRID = "#f4f4f2", "#1c1c1e", "#6b6b70", "#ffffff", "#d5d5d2", "#e1e0d9"
SPEAKER, PHONE, ON = "#2a78d6", "#eb6834", "#e8f2e9"
QUIETEST_DB, LOUDEST_DB = -100.0, -40.0
LEFT = 46  # room for the labels beside a timeline


class Panels(tk.Frame):
    def __init__(self, parent) -> None:
        super().__init__(parent, bg=BACKGROUND)
        self.camera = tk.Label(self, bg=BACKGROUND)
        self._photo: tk.PhotoImage | None = None
        self._pictured: bytes | None = None
        self.desk = self._canvas(DESK_HEIGHT)
        self.speakers = self._canvas(LINE_HEIGHT)
        self.hum = self._canvas(LINE_HEIGHT)

    def _canvas(self, height: int) -> tk.Canvas:
        canvas = tk.Canvas(self, width=WIDTH, height=height, bg=BACKGROUND, highlightthickness=0)
        canvas.pack(pady=(0, 6))
        return canvas

    def clear(self) -> None:
        self.camera.pack_forget()
        self._pictured = self._photo = None

    def draw(self, live: Live) -> None:
        if not live.history:
            return
        self._show_picture(live.picture)
        now = live.history[-1]
        self._draw_desk(now)
        self._draw_speakers(live.history)
        self._draw_hum(live.history)

    def _show_picture(self, jpeg: bytes | None) -> None:
        if not jpeg or jpeg == self._pictured:
            return
        from PIL import Image  # comes with the camera's requirements, the only time there are pictures

        picture = Image.open(io.BytesIO(jpeg)).convert("RGB")
        picture.thumbnail((WIDTH, CAMERA_HEIGHT))
        out = io.BytesIO()
        picture.save(out, format="PPM")
        self._photo, self._pictured = tk.PhotoImage(master=self, data=out.getvalue(), format="PPM"), jpeg
        self.camera.config(image=self._photo)
        if not self.camera.winfo_manager():
            self.camera.pack(before=self.desk, pady=(0, 6))

    def _draw_desk(self, now: Moment) -> None:
        canvas, middle = self.desk, WIDTH // 2
        canvas.delete("all")
        canvas.create_oval(middle - 30, 6, middle + 30, 66, fill=GREY, outline="")
        canvas.create_text(middle, 36, text="you", fill=INK, font=("Helvetica", 12))
        canvas.create_rectangle(middle - 90, 150, middle + 90, 188, fill=GREY, outline="")
        canvas.create_text(middle, 169, text="MacBook", fill=INK, font=("Helvetica", 12))
        for sign, name, level in ((-1, "Left speaker", now.left), (1, "Right speaker", now.right)):
            self._draw_speaker(middle + sign * 75, sign, name, level)
        self._draw_phone(now.hum_db)

    def _draw_speaker(self, x: int, sign: int, name: str, level: float) -> None:
        canvas, y = self.desk, 148
        sounding = level > 0.01
        canvas.create_oval(x - 11, y - 11, x + 11, y + 11, fill=SPEAKER if sounding else GREY, outline="")
        for i in range(1 + int(level * 4.99) if sounding else 0):
            r = 22 + i * 14
            canvas.create_arc(x - r, y - r, x + r, y + r, start=60, extent=60, style="arc", outline=SPEAKER, width=3)
        side = x + sign * 105
        canvas.create_text(side, 112, text=name, fill=INK, font=("Helvetica", 12))
        canvas.create_rectangle(side - 40, 124, side + 40, 134, fill=GRID, outline="")
        canvas.create_rectangle(side - 40, 124, side - 40 + 80 * level, 134, fill=SPEAKER, outline="")
        words = f"{level:.0%} of its limit" if sounding else "silent"
        canvas.create_text(side, 148, text=words, fill=FAINT, font=("Helvetica", 11))

    def _draw_phone(self, hum_db: float | None) -> None:
        canvas, x = self.desk, WIDTH - 40
        canvas.create_text(x - 6, 10, text="Phone hears", fill=INK, font=("Helvetica", 12))
        canvas.create_rectangle(x - 18, 22, x + 18, 80, fill=INK, outline="")
        if hum_db is not None:
            share = min(1.0, max(0.0, (hum_db - QUIETEST_DB) / (LOUDEST_DB - QUIETEST_DB)))
            canvas.create_rectangle(x - 10, 74 - 46 * share, x + 10, 74, fill=PHONE, outline="")
        words = "no reading" if hum_db is None else f"{hum_db:.0f} dB"
        canvas.create_text(x, 92, text=words, fill=FAINT, font=("Helvetica", 11))

    def _frame(self, canvas: tk.Canvas, title: str, history) -> None:
        canvas.delete("all")
        canvas.create_text(0, 8, text=title, anchor="w", fill=INK, font=("Helvetica", 12))
        canvas.create_rectangle(LEFT, 20, WIDTH, LINE_HEIGHT - 16, fill=CARD, outline="")
        now = history[-1].at
        for before, after in zip(history, list(history)[1:], strict=False):
            if after.cancelling:
                canvas.create_rectangle(_x(before.at, now), 20, _x(after.at, now), LINE_HEIGHT - 16, fill=ON,
                                        outline="")
        canvas.create_text(LEFT, LINE_HEIGHT - 7, text="60 s ago", anchor="w", fill=FAINT, font=("Helvetica", 10))
        canvas.create_text(WIDTH, LINE_HEIGHT - 7, text="now", anchor="e", fill=FAINT, font=("Helvetica", 10))

    def _draw_speakers(self, history) -> None:
        self._frame(self.speakers, "What the Mac's speakers play (loudest side)", history)
        for share, words in ((0.0, "silent"), (0.5, "50%"), (1.0, "limit")):
            _mark(self.speakers, share, words)
        _trace(self.speakers, history, [max(m.left, m.right) for m in history], SPEAKER)

    def _draw_hum(self, history) -> None:
        self._frame(self.hum, "How strong the hum is at the phone (green: cancelling on)", history)
        span = LOUDEST_DB - QUIETEST_DB
        for db in (-90, -70, -50):
            _mark(self.hum, (db - QUIETEST_DB) / span, f"{db} dB")
        shares = [None if m.hum_db is None else min(1.0, max(0.0, (m.hum_db - QUIETEST_DB) / span)) for m in history]
        _trace(self.hum, history, shares, PHONE)


def _x(at: float, now: float) -> float:
    return WIDTH - (now - at) / HISTORY_SEC * (WIDTH - LEFT)


def _y(share: float) -> float:
    return LINE_HEIGHT - 20 - share * (LINE_HEIGHT - 44)


def _mark(canvas: tk.Canvas, share: float, words: str) -> None:
    canvas.create_line(LEFT, _y(share), WIDTH, _y(share), fill=GRID)
    canvas.create_text(LEFT - 4, _y(share), text=words, anchor="e", fill=FAINT, font=("Helvetica", 10))


def _trace(canvas: tk.Canvas, history, shares: list, colour: str) -> None:
    """A line through the readings, broken where there is none."""
    now, run = history[-1].at, []
    for moment, share in zip(history, shares, strict=True):
        if share is not None:
            run += [_x(moment.at, now), _y(share)]
            continue
        if len(run) >= 4:
            canvas.create_line(*run, fill=colour, width=2)
        run = []
    if len(run) >= 4:
        canvas.create_line(*run, fill=colour, width=2)
