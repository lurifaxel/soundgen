"""The window a user sees: one screen at a time and at most two buttons. Start at `UserWindow`.

It starts the phone's server and `run.py` by itself and shows the screens `run.py` prints. Closing it
switches the sound off.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tkinter as tk
from collections.abc import Callable

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.user_mode.phone_page import start_server
from noise_cancelling.user_mode.run import SCREEN_LINE
from noise_cancelling.window.app import BACKGROUND, BLUE, FAINT, GREEN, INK, POLL_MS, Button
from noise_cancelling.window.process import Run

WIDTH, CODE_PX = 520, 300
QUIET_MARGIN = 4  # white modules around the code, without which a camera may not find it
FIRST = {"screen": "starting", "title": "Starting", "text": "One moment.", "buttons": []}
ENDED = {"screen": "stopped", "title": "Quiet is off", "text": "It stopped unexpectedly.",
         "buttons": [("Try again", "again")]}


def run_command(options: list[str]) -> list[str]:
    return [sys.executable, "-m", "noise_cancelling.user_mode.run", *options]


class UserWindow(tk.Tk):
    def __init__(self, options: list[str], *, start: Callable[[list[str]], Run] = Run,
                 server: Callable[[], subprocess.Popen | None] = lambda: start_server(
                     APP_ROOT / "runs" / "user" / "phone_server.log")) -> None:
        super().__init__()
        self.title("Quiet")
        self.configure(bg=BACKGROUND, padx=28, pady=24)
        self.options, self._start = options, start
        self.run: Run | None = None
        self.screen: dict = FIRST
        self.heading = tk.Label(self, bg=BACKGROUND, fg=INK, font=("Helvetica", 28, "bold"), wraplength=WIDTH)
        self.heading.pack()
        self.words = tk.Label(self, bg=BACKGROUND, fg=INK, font=("Helvetica", 16), wraplength=WIDTH, pady=12)
        self.words.pack()
        self.code = tk.Canvas(self, width=CODE_PX, height=CODE_PX, bg="white", highlightthickness=0)
        self.address = tk.Label(self, bg=BACKGROUND, fg=FAINT, font=("Helvetica", 12))
        self.buttons = tk.Frame(self, bg=BACKGROUND)
        self.buttons.pack(pady=(8, 0))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<space>", lambda _: self.press("t") if self._offers("t") else None)
        self.server = server()
        self.start()
        self.lift()
        self.focus_force()

    def start(self) -> None:
        command = run_command([word for word in self.options if word != "--first-time" or self.run is None])
        self.show(FIRST)
        self.run = self._start(command)
        self.after(POLL_MS, self.poll)

    def poll(self) -> None:
        run = self.run
        ended = run.ended()  # before reading, so that nothing written last is missed
        for line in run.output():
            print(line, flush=True)  # for the terminal it was started from
            if line.startswith(SCREEN_LINE):
                self.show(json.loads(line[len(SCREEN_LINE):]))
        run.overdue()
        if not ended:
            self.after(POLL_MS, self.poll)
        elif self.screen["screen"] != "stopped":
            self.show(ENDED)

    def press(self, line: str) -> None:
        if line == "again":
            self.start()
        else:
            self.run.send(line)

    def _offers(self, line: str) -> bool:
        return any(one == line for _, one in self.screen.get("buttons", []))

    def show(self, screen: dict) -> None:
        self.screen = screen
        self.heading.config(text=screen["title"], fg=GREEN if screen["screen"] == "quiet" else INK)
        self.words.config(text=screen["text"])
        self._draw_code(screen.get("qr", ""))
        for old in self.buttons.winfo_children():
            old.destroy()
        for i, (label, line) in enumerate(screen["buttons"]):
            Button(self.buttons, label, lambda line=line: self.press(line), FAINT if i else BLUE,
                   size=13 if i else 20).pack(pady=4)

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
        self.code.pack(before=self.buttons)
        self.address.config(text=address)
        self.address.pack(before=self.buttons, pady=(6, 0))

    def close(self) -> None:
        """Switch the sound off before the window goes."""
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
    UserWindow(list(sys.argv[1:] if argv is None else argv)).mainloop()


if __name__ == "__main__":
    main()
