"""The window a user sees: one screen at a time and at most two buttons. Start at `UserWindow`.

It starts the phone's server and `run.py` by itself and shows the screens `run.py` prints. Closing it
switches the sound off.

Opened with nothing asked for (`main`), it starts always-on (`always_screen.py`) at once. "Improve" stops that
and goes on to `run.py`, which asks phone or sliders.
"Put the phone beside your head" (`beside.py`) keeps always-on playing until the phone is in place.

D shows and hides what the camera sees, beside the screen; the window is wider while it shows.
"""

from __future__ import annotations

import faulthandler
import json
import os
import signal
import subprocess
import sys
import tkinter as tk
import traceback
from collections.abc import Callable

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.user_mode import always_screen, beside
from noise_cancelling.user_mode.camera_view import VIEW_WIDTH, CameraView
from noise_cancelling.user_mode.ear_drawing import EarDrawing
from noise_cancelling.user_mode.night_screen import NIGHT_BUTTON, NightScreen
from noise_cancelling.user_mode.phone_page import URL, address, phone_ready, start_server
from noise_cancelling.user_mode.run import SCREEN_LINE
from noise_cancelling.user_mode.session import SCREENS
from noise_cancelling.window.app import BACKGROUND, BLUE, FAINT, GREEN, INK, POLL_MS
from noise_cancelling.window.process import Run

WIDTH, HEIGHT, CODE_PX = 560, 660, 300
SIDE, TOP = 20, 36  # the space around
SLIDER_LONG, SLIDER_KNOB = 440, 48
TEXT_WIDE = WIDTH - 2 * SIDE - 60  # where lines of text break, clear of the window's sides
BUTTON_WIDE, BUTTON_INSIDE = 400, 20  # all buttons alike, with this much to each side of the words
BUTTON_TEXT = BUTTON_WIDE - 2 * BUTTON_INSIDE
PHONE_LOOK_MS = 700
QUIET_MARGIN = 4  # white modules around the code, without which a camera may not find it
STOP = ("Turn off", "stop")  # the window's own, where the sound side offers no way to: it ends the run
SILENT = ("stopped", "starting", "how", "which_ear")  # screens with nothing playing
FIRST = dict(zip(("title", "text", "buttons"), SCREENS["starting"], strict=True), screen="starting")
ENDED = {"screen": "stopped", "title": "Quiet is off", "text": "Something went wrong. Give it another go.",
         "buttons": [("Try again", "again")]}
MAIN_COLOURS = (BLUE, "#2a70d6", "#174a8c", "white")  # as it is, under the pointer, pressed, lettering
OTHER_COLOURS = ("#e4e4e1", "#d6d6d2", "#c4c4bf", INK)


def run_command(options: list[str]) -> list[str]:
    return [sys.executable, "-m", "noise_cancelling.user_mode.run", *options]


class PushButton(tk.Label):
    """A button that lights up under the pointer and darkens while held. macOS ignores `tk.Button`'s colours."""

    def __init__(self, parent, text: str, press: Callable[[], object], colours: tuple, size: int) -> None:
        self.rest, self.over, self.down, ink = colours
        super().__init__(parent, text=text, bg=self.rest, fg=ink, font=("Helvetica", size, "bold"),
                         padx=BUTTON_INSIDE, pady=12, wraplength=BUTTON_TEXT, cursor="hand2")
        self.press, self.inside, self.held = press, False, False
        self.bind("<Enter>", lambda _: self._point(inside=True))
        self.bind("<Leave>", lambda _: self._point(inside=False))
        self.bind("<ButtonPress-1>", lambda _: self._hold(held=True))
        self.bind("<ButtonRelease-1>", lambda _: self._hold(held=False))

    def _point(self, *, inside: bool) -> None:
        self.inside = inside
        self._colour()

    def _hold(self, *, held: bool) -> None:
        pressed, self.held = self.held and not held and self.inside, held
        self._colour()
        if pressed:  # on release over the button, so that a press can be taken back
            self.press()

    def _colour(self) -> None:
        self.config(bg=self.down if self.held and self.inside else self.over if self.inside else self.rest)


class UserWindow(tk.Tk):
    def __init__(self, options: list[str], *, always: bool = False, start: Callable[[list[str]], Run] = Run,
                 server: Callable[[], subprocess.Popen | None] = lambda: start_server(
                     APP_ROOT / "runs" / "user" / "phone_server.log"),
                 phone: tuple = (lambda: phone_ready(URL), address)) -> None:
        super().__init__()
        self.title("Quiet")
        self.configure(bg=BACKGROUND, padx=SIDE, pady=TOP)
        self.geometry(f"{WIDTH}x{HEIGHT}")
        self.resizable(False, False)
        self.options, self._start = options, start
        self.mode = "always" if always else "tune"
        self.next_mode = ""  # what to start once the run has let go of the sound
        self.phone_ready, self.phone_address = phone
        self.placing = False  # the phone is being put beside the head, always-on still playing
        self.halted = False  # turned off by ending the run: what it still says is not shown
        self.latest: dict = FIRST  # always-on's last screen, to come back to
        self.log = APP_ROOT / "runs" / "user" / "app.log"
        self.run: Run | None = None
        self.screen: dict = FIRST
        self.at_step: int | None = None  # which slide the slider was last set for
        screen = tk.Frame(self, bg=BACKGROUND, width=WIDTH - 2 * SIDE, height=HEIGHT - 2 * TOP)
        screen.pack(side="left", expand=True)
        screen.pack_propagate(False)  # the same place whether or not the camera shows beside it
        self.view = CameraView(self)
        self.bind("<KeyPress-d>", lambda _: self.toggle_view())
        self.bind("<KeyPress-D>", lambda _: self.toggle_view())
        self.buttons = tk.Frame(screen, bg=BACKGROUND)
        self.buttons.pack(side="bottom", fill="x", padx=(WIDTH - 2 * SIDE - BUTTON_WIDE) // 2)
        body = tk.Frame(screen, bg=BACKGROUND)  # what is said and shown, midway between the top and the buttons
        body.pack(expand=True, fill="x")
        self.heading = tk.Label(body, bg=BACKGROUND, fg=INK, font=("Helvetica", 28, "bold"), wraplength=TEXT_WIDE)
        self.heading.pack()
        self.words = tk.Label(body, bg=BACKGROUND, fg=INK, font=("Helvetica", 16), wraplength=TEXT_WIDE, pady=16)
        self.words.pack()
        self.ear = EarDrawing(body, BACKGROUND)
        self.code = tk.Canvas(body, width=CODE_PX, height=CODE_PX, bg="white", highlightthickness=0)
        self.address = tk.Label(body, bg=BACKGROUND, fg=FAINT, font=("Helvetica", 12))
        self.slider = tk.Scale(body, from_=0, to=1000, orient="horizontal", showvalue=False, length=SLIDER_LONG,
                               width=36, sliderlength=SLIDER_KNOB, bg=BACKGROUND, highlightthickness=0,
                               command=lambda at: self.run.send(f"v {int(at) / 1000:.3f}"))
        self.likely = tk.Frame(body, width=SLIDER_LONG + 80, height=40, bg=BACKGROUND)
        self.pointer = tk.Label(self.likely, text="▲\nlikely here", bg=BACKGROUND, fg=FAINT, font=("Helvetica", 12))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.createcommand("tk::mac::Quit", self.close)  # Cmd+Q would otherwise skip `close`
        self.bind("<space>", lambda _: self.press("t") if self._offers("t") or self.screen.get("space") else None)
        self.night = NightScreen(self) if "--bed" in options else None
        if self.night:  # one key each, to find in the dark
            self.bind("<KeyPress-s>", lambda _: self.press("x") if self._offers("x") else None)
        self.server = server()
        self.start()
        self.lift()
        self.focus_force()

    def start(self) -> None:
        self.halted = False
        words = [word for word in self.options if word != "--first-time" or self.run is None]
        if self.mode == "always":
            command = always_screen.command(words)
        else:
            command = run_command([*words, "--beside"] if self.mode == "beside" else words)
        self.show(FIRST)
        self.view.forget()
        self.view.off = self.mode == "beside" or bool({"--by-ear", "--no-camera"} & set(self.options))
        self.run = self._start(command)
        self.after(POLL_MS, self.poll)

    def poll(self) -> None:
        run = self.run
        ended = run.ended()  # before reading, so that nothing written last is missed
        if not ended:
            self.after(POLL_MS, self.poll)  # first: an error below must not stop the screens coming
        for line in run.output():
            print(line, flush=True)  # for the terminal it was started from
            self._keep(line)
            self.view.heard(line)
            if line.startswith(SCREEN_LINE):
                said = json.loads(line[len(SCREEN_LINE):])
                if self.mode == "always":
                    self.latest = said = always_screen.screen_of(said)
                if not (self.next_mode or self.placing or self.halted):
                    self.show(said)
        run.overdue()
        if ended and self.next_mode:
            self.mode, self.next_mode = self.next_mode, ""
            self.start()
        elif ended and self.screen["screen"] != "stopped":
            self.show(ENDED)

    def report_callback_exception(self, kind, problem, where) -> None:
        """An error in the window goes to the log as well as the terminal, and the window stays."""
        words = "".join(traceback.format_exception(kind, problem, where))
        print(words, file=sys.stderr, flush=True)
        self._keep(f"window error: {words}")

    def toggle_view(self) -> None:
        self._keep(f"window: D, the camera view was {'open' if self.view.pictures else 'closed'}")
        if self.view.pictures:
            self.view.close()
            self.view.pack_forget()
            self.geometry(f"{WIDTH}x{HEIGHT}")
        else:
            self.geometry(f"{WIDTH + VIEW_WIDTH + SIDE}x{HEIGHT}")
            self.view.pack(side="left", padx=(SIDE, 0))
            self.view.open()
        self._keep("window: D done")

    def _keep(self, line: str) -> None:
        """Everything the sound side and the camera say, to find out later why something did not work."""
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8") as log:
            log.write(line + "\n")

    def press(self, line: str) -> None:
        if line == "again":
            self.start()
            return
        switch = {always_screen.IMPROVE[1]: "tune", beside.PLACED[1]: "beside", beside.AUTOMATIC[1]: "always"}
        if line in switch:
            self._switch(switch[line])
            return
        if line == STOP[1]:
            self.placing, self.halted = False, True
            self.run.stop()
            self.show({**ENDED, "text": "Turn it back on whenever you like.",
                       "buttons": [("Turn on", "again"), *([] if self.mode == "always" else [beside.AUTOMATIC])]})
            return
        if line == beside.BESIDE[1]:
            self.placing = True
            self._place()
            return
        if line == beside.BACK[1]:
            self.placing = False
            self.show(self.latest)
            return
        self.run.send(line)
        if self.screen["screen"] == "how" and line == "e":
            self.view.off = True  # by ear, the camera is never opened
        if line == "":  # measuring takes a few seconds: say the press was heard
            self.show({**self.screen, "text": "Measuring. Keep it still, to within 1 cm.", "buttons": []})

    def _switch(self, mode: str) -> None:
        """Start `mode` once this run has let go of the sound."""
        self.placing = False
        self.show(FIRST)
        if self.run.ended():  # turned off before: nothing is polling it
            self.mode = mode
            self.start()
        else:
            self.next_mode = mode
            self.run.stop()

    def _place(self) -> None:
        """Ask for the phone to be put down, or first for its page, looking again until it is there."""
        if not self.placing:
            return
        ready = self.phone_ready()
        screen = beside.placing(ready, "" if ready else self.phone_address())
        if screen["screen"] != self.screen["screen"]:
            self.show(screen)
        if not ready:
            self.after(PHONE_LOOK_MS, self._place)

    def _offers(self, line: str) -> bool:
        return any(one == line for _, one in self.screen.get("buttons", []))

    def show(self, screen: dict) -> None:
        screen = self._with_off(screen)
        same_buttons = screen["buttons"] == self.screen.get("buttons") and self.buttons.winfo_children()
        self.screen = screen
        self.heading.config(text=screen["title"], fg=GREEN if screen["screen"] == "quiet" else INK)
        self.words.config(text=screen["text"])
        self.ear.draw(screen["screen"])
        self._draw_code(screen.get("qr", ""))
        self._draw_slider(screen.get("slider"), screen.get("at", 0.5), screen.get("mark", True))
        if same_buttons:  # redrawn, a button being pressed would be lost
            return
        for old in self.buttons.winfo_children():
            old.destroy()
        for i, (label, line) in enumerate(screen["buttons"]):
            colours = NIGHT_BUTTON if self.night else OTHER_COLOURS if i else MAIN_COLOURS
            PushButton(self.buttons, label, lambda line=line: self.press(line), colours,
                       18 if not i or screen["screen"] == "which_ear" else 14).pack(pady=5, fill="x")
        if self.night:
            self.night.show(screen["screen"])

    def _with_off(self, screen: dict) -> dict:
        """There is always a way to silence: a button is added where the sound side offers none."""
        if screen["screen"] in SILENT or {line for _, line in screen["buttons"]} & {"t", STOP[1]}:
            return screen
        own = ("Turn off", "t") if self.mode == "always" and not self.placing else STOP
        return {**screen, "buttons": [*screen["buttons"], own]}

    def _draw_slider(self, step: int | None, at: float, mark: bool) -> None:
        """A screen with a `slider` has one, put `at` its start at each new step, which `mark` points out as likely."""
        if step is None:
            self.slider.pack_forget()
            self.likely.pack_forget()
            self.at_step = None
        elif step != self.at_step:
            self.at_step = step
            self.slider.pack(pady=(24, 0))
            self.likely.pack_forget()
            if mark:
                self.likely.pack()
                under = (40 + SLIDER_KNOB / 2 + at * (SLIDER_LONG - SLIDER_KNOB)) / (SLIDER_LONG + 80)
                self.pointer.place(relx=under, anchor="n")
            self.slider.set(round(1000 * at))

    def _draw_code(self, address: str) -> None:
        self.code.pack_forget()
        self.address.pack_forget()
        if not address:
            return
        import segno

        rows = list(segno.make(address, error="l").matrix)
        side = CODE_PX // (len(rows) + 2 * QUIET_MARGIN)
        edge = (CODE_PX - side * len(rows)) // 2
        self.code.delete("all")
        for y, row in enumerate(rows):
            for x, dark in enumerate(row):
                if dark:
                    left, top = edge + x * side, edge + y * side
                    self.code.create_rectangle(left, top, left + side, top + side, fill="black", outline="")
        self.code.pack()
        self.address.config(text=address)
        self.address.pack(pady=(8, 0))

    def close(self) -> None:
        """Switch the sound off before the window goes."""
        self._keep("window: closing")
        self.view.close()
        if self.run and self.run.running():
            self.run.stop()
            try:
                self.run.process.wait(5.0)
            except subprocess.TimeoutExpired:  # the sound must not outlive the window
                self.run.process.kill()
        if self.server and self.server.poll() is None:
            self.server.terminate()
        self.destroy()


def main(argv: list[str] | None = None) -> None:
    log = APP_ROOT / "runs" / "user" / "app.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as crashes:
        faulthandler.enable(crashes)  # a crash in Tk or a library leaves where it was
        if hasattr(signal, "SIGUSR1"):
            faulthandler.register(signal.SIGUSR1, crashes)  # `kill -USR1` a stuck window to see where it is
        options = list(sys.argv[1:] if argv is None else argv)
        os.environ["NOISE_VIEW_IN_WINDOW"] = "1"  # the camera's page must not open a browser
        always = not {"--bed", "--by-ear", "--first-time", "--tune"} & set(options)
        UserWindow([word for word in options if word != "--tune"], always=always).mainloop()


if __name__ == "__main__":
    main()
