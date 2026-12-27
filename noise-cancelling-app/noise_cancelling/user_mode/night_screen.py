"""The window at night: black, dim, and nothing at all once it is quiet. Start at `NightScreen`.

The Mac is kept from sleeping while the window is open (its display may sleep, which is darker still). A move
of the pointer or a key brings the words back.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tkinter as tk

BLACK, DIM, FAINTER = "#000000", "#6e6a66", "#4a4744"
# As `window.MAIN_COLOURS`: as it is, under the pointer, pressed, lettering.
NIGHT_BUTTON = ("#1c1c1e", "#2a2a2d", "#111113", DIM)
BLANK_AFTER_MS = 10_000
MAY_BLANK = ("quiet", "off", "hum_gone", "paused")


def keep_awake() -> subprocess.Popen | None:
    """Until this process ends. None where there is no `caffeinate`, as off a Mac."""
    if not shutil.which("caffeinate"):
        return None
    return subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])


class NightScreen:
    def __init__(self, window: tk.Tk) -> None:
        self.window = window
        self.cover = tk.Frame(window, bg=BLACK, cursor="none")
        self.screen = ""
        self._timer: str | None = None
        keep_awake()
        window.attributes("-fullscreen", True)
        window.bind("<Escape>", lambda _: window.attributes("-fullscreen", False))
        for event in ("<Motion>", "<KeyPress>", "<ButtonPress>"):
            window.bind_all(event, lambda _: self.wake(), add="+")

    def show(self, screen: str) -> None:
        """Call after the window has drawn `screen`."""
        self.screen = screen
        self.darken(self.window)
        self.wake()

    def darken(self, widget: tk.Misc) -> None:
        if isinstance(widget, tk.Label) and widget.master.winfo_class() != "Canvas":
            if not hasattr(widget, "rest"):  # a button brings its own night colours
                widget.config(bg=BLACK, fg=FAINTER if widget.cget("font").endswith("12") else DIM)
        elif isinstance(widget, (tk.Tk, tk.Frame)):
            widget.config(bg=BLACK)
        elif isinstance(widget, tk.Canvas) and widget.cget("bg") != "white":  # the code must stay readable
            widget.config(bg=BLACK)
        for child in widget.winfo_children():
            self.darken(child)

    def wake(self) -> None:
        self.cover.place_forget()
        if self._timer:
            self.window.after_cancel(self._timer)
            self._timer = None
        if self.screen in MAY_BLANK:
            self._timer = self.window.after(BLANK_AFTER_MS, self.blank)

    def blank(self) -> None:
        self._timer = None
        self.cover.place(x=0, y=0, relwidth=1, relheight=1)
        self.cover.lift()
