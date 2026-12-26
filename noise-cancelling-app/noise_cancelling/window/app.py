"""The window: one instruction at a time, the reduction at each ear, and a Stop that is always there.

Beside it, while a run goes, is what is sounding right now (`panels.py`).

"Live mode" runs `scripts/live_cancel.py` instead: cancelling at the phone, with no calibration. It cancels
whatever steady tones it hears there.

It can also just listen and say whether there is a hum it could reduce (`listen/hum_check.py`).
"""

from __future__ import annotations

import os
import sys
import tkinter as tk

from noise_cancelling.window.live import SERVER, Live
from noise_cancelling.window.live_mode import SPEAKERS_LINE
from noise_cancelling.window.panels import Panels
from noise_cancelling.window.problems import plain_problem
from noise_cancelling.window.process import FAILED, Run, run_options
from noise_cancelling.window.state import SIDES, State

# After a normal run, switching on and off by hand. No blind rounds.
LISTEN = ["--listen", "--listen-rounds", "0"]
BACKGROUND, INK, FAINT, CARD = "#f4f4f2", "#1c1c1e", "#6b6b70", "#ffffff"
BLUE, RED, GREEN, GREY = "#1f5fbf", "#c62828", "#2e7d32", "#d5d5d2"
WIDTH = 560
POLL_MS = 100


def command(options: list[str], practice: bool) -> list[str]:
    module = "noise_cancelling.window.practice" if practice else "noise_cancelling.window.start"
    return [sys.executable, "-m", module, *run_options(options), *LISTEN]


def check_command(practice: bool) -> list[str]:
    return [sys.executable, "-m", "noise_cancelling.listen.hum_check", *(["--demo"] if practice else [])]


def live_command() -> list[str]:
    return [sys.executable, "-m", "noise_cancelling.window.live_mode"]


def main(argv: list[str] | None = None) -> None:
    options = list(sys.argv[1:] if argv is None else argv)
    practice = "--practice" in options
    if practice:
        options.remove("--practice")
    Window(command(options, practice), practice).mainloop()


class Button(tk.Label):
    """A coloured button. macOS ignores the colours of `tk.Button`."""

    def __init__(self, parent, text: str, press, colour: str = BLUE, size: int = 15) -> None:
        super().__init__(parent, text=text, bg=colour, fg="white", font=("Helvetica", size, "bold"),
                         padx=22, pady=10, cursor="hand2")
        self.bind("<Button-1>", lambda _: press())


class Window(tk.Tk):
    def __init__(self, run_command: list[str], practice: bool = False) -> None:
        super().__init__()
        self.title("Noise canceller" + (" (practice, no sound)" if practice else ""))
        self.configure(bg=BACKGROUND, padx=20, pady=16)
        self.run_command = run_command
        self.check_command = check_command(practice)
        self.live_command = None if practice else live_command()  # it needs the real desk
        self.mode = "run"  # or "check" for a hum check, or "live" for live cancelling
        self.run: Run | None = None
        self.live: Live | None = None
        self.server = None if practice else SERVER  # where the phone's readings are
        os.environ["NOISE_VIEW_IN_WINDOW"] = "1"  # the camera page is shown here, not in a browser
        self.state_ = State(title="Ready", detail="Turn the hum on and sit as you will sit. Plug in and unlock the "
                                                  "phone, or connect it over Wi-Fi with web_phone.py.")
        self.printed: list[str] = []
        self._shown: tuple = ()
        self._build()
        self.bind("<Escape>", lambda _: self.stop())
        self.bind("<Return>", lambda _: self._press_first())
        self.bind("<space>", lambda _: self._toggle())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.show()
        self.lift()  # started from a terminal, which would otherwise stay in front
        self.focus_force()

    def start(self, mode: str = "run", ears: bool = False) -> None:
        self.state_, self.printed, self.mode = State(), [], mode
        if mode == "live":
            self.state_.title = "Live cancelling"
            self.state_.detail = "Keep the phone by your ear. It cancels the steady tones it hears there."
        if mode == "check":
            self.state_.title = "Listening"
            self.state_.detail = "About 20 seconds. Nothing is played. Keep quiet and leave things as they are."
        commands = {"run": self.run_command, "check": self.check_command, "live": self.live_command}
        self.run = Run(commands[mode] + (["--ears"] if ears else []))
        self._end_live()
        if mode != "check":
            self.live = Live(self.server)
            self.panels.clear()
            self.panels.grid()
        self.show()
        self.after(POLL_MS, self.poll)

    def choose(self, line: str) -> None:
        if not self.run or not self.state_.choices:
            return
        typed = self.entry.get().strip() if self.state_.asks_text else ""
        self.entry.delete(0, "end")
        self.state_.choices, self.state_.asks_text = [], False  # one press per question
        self.run.send(typed or line)
        self.show()

    def stop(self) -> None:
        if self.run and self.run.running():
            self.state_.title, self.state_.detail, self.state_.choices = "Stopping", "Switching the sound off.", []
            self.run.stop()
            self.show()

    def close(self) -> None:
        """Switch the sound off before the window goes."""
        if self.run and self.run.running():
            self.run.stop()
            try:
                self.run.process.wait(5.0)
            except Exception:  # noqa: BLE001 - whatever happens, the sound must not outlive the window
                self.run.process.kill()
        self._end_live()
        self.destroy()

    def _end_live(self) -> None:
        if self.live:
            self.live.close()
            self.live = None

    def poll(self) -> None:
        run = self.run
        ended = run.ended()  # before reading, so that nothing written last is missed
        if self.mode == "check":
            self._poll_check(run, ended)
            return
        self._take_output(run)
        for event in run.events():
            self.live.event(event)
            if run.stopping_since is None:  # after Stop, nothing more is asked
                self.state_.take(event)
        run.overdue()
        self.live.follow(run.folder)
        self.live.sample(bool(self.state_.cancelling))
        self.panels.draw(self.live)
        if ended:
            self._finish(run)
        self.show()
        if not ended:
            self.after(POLL_MS, self.poll)

    def _poll_check(self, run: Run, ended: bool) -> None:
        self.printed += run.output()
        run.overdue()
        if not ended:
            self.after(POLL_MS, self.poll)
        elif run.stopping_since is not None:
            self.state_.title, self.state_.detail, self.state_.finished = "Stopped", "Stopped listening.", True
        else:
            self.state_.title, self.state_.finished = "Hum check done", True
            self.state_.detail = "The result is in its own window."
            self._report("\n".join(line for line in self.printed if not line.startswith("Listening for")))
        self.show()

    def _report(self, words: str) -> None:
        report = tk.Toplevel(self, bg=BACKGROUND, padx=20, pady=16)
        report.title("Hum check")
        tk.Label(report, text=words, bg=BACKGROUND, fg=INK, font=("Helvetica", 14), justify="left",
                 wraplength=WIDTH).pack(anchor="w")
        self.report = report

    def _take_output(self, run: Run) -> None:
        """Warnings and the phone setup are only printed, not events."""
        for line in run.output():
            self.live.line(line)
            if line.startswith(SPEAKERS_LINE):
                continue
            self.printed.append(line)
            if not any(one.startswith("Traceback") for one in self.printed):  # `_finish` puts that in a sentence
                self._take_line(line, run.stopping_since is None)

    def _take_line(self, line: str, going: bool) -> None:
        if self.mode == "live" and going and not line.startswith(("Not started:", "getting the phone ready")):
            self.state_.live_line(line)
        if line.startswith(("Not started:", "getting the phone ready")):
            self.state_.detail = line
        if line.startswith("Not started:"):
            self.state_.say(line)
        elif "warning:" in line:  # a prompt has no line end, so one may come before it
            self.state_.say(line[line.index("warning:"):])

    def _finish(self, run: Run) -> None:
        refused = next((line for line in self.printed if line.startswith("Not started:")), "")
        why = refused or run.why_stopped()
        if why and not refused and why != "Stopped by you." and run.process.returncode != 0:
            why = plain_problem(self.printed, "" if why == FAILED else why)
        self.state_.end(why)

    # Layout

    def _build(self) -> None:
        left = tk.Frame(self, bg=BACKGROUND)
        left.grid(row=0, column=0, sticky="n")
        self.panels = Panels(self)  # shown from the first run on
        self.panels.grid(row=0, column=1, sticky="n", padx=(20, 0))
        self.panels.grid_remove()

        def label(size: int, colour: str = INK, weight: str = "normal", parent=left, **more) -> tk.Label:
            return tk.Label(parent, bg=parent["bg"], fg=colour, font=("Helvetica", size, weight), **more)

        self.heading = label(22, weight="bold", anchor="w")
        self.heading.pack(fill="x")
        self.detail = label(14, anchor="nw", justify="left", wraplength=WIDTH, height=4)
        self.detail.pack(fill="x", pady=(6, 8))

        self.head = tk.Canvas(left, width=WIDTH, height=150, bg=BACKGROUND, highlightthickness=0)
        self.head.pack()

        self.entry = tk.Entry(left, font=("Helvetica", 14), width=40, bg=CARD, fg=INK, insertbackground=INK)
        self.buttons = tk.Frame(left, bg=BACKGROUND, height=52)
        self.buttons.pack(fill="x", pady=8)

        ears = tk.Frame(left, bg=BACKGROUND)
        ears.pack(fill="x", pady=8)
        self.ear_tiles = ears
        self.tiles = {}
        for column, side in enumerate(SIDES):
            tile = tk.Frame(ears, bg=CARD, padx=12, pady=10)
            tile.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (8, 0))
            ears.columnconfigure(column, weight=1, uniform="ears")
            label(13, FAINT, parent=tile, text=f"{side.title()} ear").pack()
            number = label(30, weight="bold", parent=tile)
            number.pack()
            words = label(12, FAINT, parent=tile)
            words.pack()
            self.tiles[side] = (number, words)

        self.message = label(12, FAINT, anchor="nw", justify="left", wraplength=WIDTH, height=5)
        self.message.pack(fill="x", pady=(4, 8))
        self.stop_button = Button(left, "STOP (Esc)", self.stop, RED, size=17)
        self.stop_button.pack(fill="x")

    def show(self) -> None:
        state = self.state_
        running = bool(self.run and self.run.running())
        now = (state.title, state.detail, tuple(c.label for c in state.choices), state.asks_text, state.ear,
               tuple(state.reductions.items()), len(state.messages), running)
        if now == self._shown:
            return
        self._shown = now
        self.heading.config(text=state.title, fg=GREEN if state.cancelling else INK)
        self.detail.config(text=state.detail)
        self.message.config(text="\n".join(state.messages[-4:]))
        self.stop_button.config(bg=RED if running else GREY)
        self._show_buttons(running)
        self._show_ears()
        self._draw_head(state.ear)
        if self.mode == "live":  # it measures no ears
            self.head.pack_forget()
            self.ear_tiles.pack_forget()
        elif not self.head.winfo_manager():
            self.head.pack(after=self.detail)
            self.ear_tiles.pack(after=self.buttons, fill="x", pady=8)

    def _show_buttons(self, running: bool) -> None:
        for old in self.buttons.winfo_children():
            old.destroy()
        self.entry.pack_forget()
        if self.state_.asks_text:
            self.entry.pack(before=self.buttons, anchor="w")
            self.entry.focus_set()
        many = len(self.state_.choices) > 3  # then in rows, so that the window stays as wide as it is
        for i, choice in enumerate(self.state_.choices):
            button = Button(self.buttons, choice.label, lambda line=choice.line: self.choose(line),
                            BLUE if i == 0 else FAINT)
            if many:
                button.grid(row=i // 3, column=i % 3, sticky="ew", padx=(0, 8), pady=(0, 6))
            else:
                button.pack(side="left", padx=(0, 10))
        if not running:
            Button(self.buttons, "Start again" if self.state_.finished else "Start", self.start).pack(side="left")
            Button(self.buttons, "Check for a hum", lambda: self.start("check"), FAINT).pack(side="left", padx=10)
            if self.live_command:
                Button(self.buttons, "Live mode", lambda: self.start("live"), FAINT).pack(side="left")
                Button(self.buttons, "Live + ears", lambda: self.start("live", ears=True), FAINT).pack(
                    side="left", padx=10)

    def _press_first(self) -> None:
        if self.state_.choices:
            self.choose(self.state_.choices[0].line)
        elif not (self.run and self.run.running()):
            self.start()

    def _toggle(self) -> None:
        """Space in live mode: the anti-tones off and on, also while something is asked."""
        if self.mode == "live" and self.run and self.run.running() and not self.state_.asks_text:
            self.run.send("t")

    def _show_ears(self) -> None:
        for side, (number, words) in self.tiles.items():
            db = self.state_.reductions.get(side)
            if db is None:
                number.config(text="–", fg=FAINT)
                words.config(text="not measured yet")
            else:
                number.config(text=f"{abs(db):.1f} dB", fg=GREEN if db > 0 else RED)
                words.config(text="quieter with cancelling on" if db > 0 else "LOUDER with cancelling on")

    def _draw_head(self, ear: str) -> None:
        """Your head from behind, so that left is left, with the phone where it belongs."""
        canvas, middle = self.head, WIDTH // 2
        canvas.delete("all")
        canvas.create_oval(middle - 48, 18, middle + 48, 132, fill=GREY, outline="")
        for side, sign in zip(SIDES, (-1, 1), strict=True):
            x = middle + sign * 52
            canvas.create_oval(x - 9, 62, x + 9, 92, fill=BLUE if side == ear else GREY, outline="")
            canvas.create_text(middle + sign * 150, 140, text=side.upper(), fill=FAINT, font=("Helvetica", 11))
            if side == ear:
                phone = middle + sign * 82
                canvas.create_rectangle(phone - 13, 42, phone + 13, 108, fill=INK, outline=BLUE, width=3)
                canvas.create_text(phone + sign * 62, 75, text="phone", fill=BLUE, font=("Helvetica", 13, "bold"))
