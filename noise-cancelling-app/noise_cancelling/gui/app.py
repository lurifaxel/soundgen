"""The window. Get the testbed ready first: see docs/runbook.md."""

from __future__ import annotations

import queue
import tkinter as tk
from tkinter import ttk

from noise_cancelling.gui.runner import Runner
from noise_cancelling.gui.settings import Settings
from noise_cancelling.play.devices import output_device_names

COLUMNS = ("Tone", "Before", "Now", "Quieter by", "Status")


def main() -> None:
    Window(output_device_names()).mainloop()


class Window(tk.Tk):
    def __init__(self, speakers: list[str]) -> None:
        super().__init__()
        self.title("Noise canceller")
        self.runner: Runner | None = None
        self.settings = self._build_choices(speakers)
        self.start_button, self.stop_button = self._build_buttons()
        self.table = self._build_table()
        self.log = self._build_log()
        self.protocol("WM_DELETE_WINDOW", self.close)

    def start(self) -> None:
        self.table.delete(*self.table.get_children())
        chosen = Settings(**{name: variable.get() for name, variable in self.settings.items()})
        self.runner = Runner(chosen)
        self.runner.start()
        self._running(True)
        self._poll()

    def stop(self) -> None:
        if self.runner:
            self._write("stopping...")
            self.runner.stop()

    def close(self) -> None:
        """Switch the speakers off before the window goes."""
        if self.runner and self.runner.running():
            self.runner.stop()
            self.runner.wait(5.0)
        self.destroy()

    def show_events(self) -> None:
        while self.runner:
            try:
                kind, value = self.runner.events.get_nowait()
            except queue.Empty:
                return
            if kind == "tones":
                self._show_tones(value)
            elif kind == "log":
                self._write(value)
            else:
                self.runner = None
                self._running(False)

    def _poll(self) -> None:
        self.show_events()
        if self.runner:
            self.after(200, self._poll)

    def _show_tones(self, rows: list[tuple]) -> None:
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert("", "end", values=row)

    def _write(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def _running(self, running: bool) -> None:
        self.start_button.state(["disabled" if running else "!disabled"])
        self.stop_button.state(["!disabled" if running else "disabled"])

    # Layout

    def _build_choices(self, speakers: list[str]) -> dict[str, tk.StringVar]:
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="x")
        defaults = Settings()
        variables = {name: tk.StringVar(self, value=getattr(defaults, name))
                     for name in ("anti_speaker", "mode", "test_tones", "test_speaker")}
        widgets = (
            ("Cancel with", ttk.Combobox(frame, textvariable=variables["anti_speaker"], values=speakers)),
            ("Mode", ttk.Combobox(frame, textvariable=variables["mode"], values=("probe", "reuse"),
                                  state="readonly")),
            ("Test tones (e.g. 180:0.03)", ttk.Entry(frame, textvariable=variables["test_tones"])),
            ("Test speaker", ttk.Combobox(frame, textvariable=variables["test_speaker"], values=speakers)),
        )
        for row, (label, widget) in enumerate(widgets):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=2)
            widget.grid(row=row, column=1, sticky="ew", pady=2)
        frame.columnconfigure(1, weight=1)
        return variables

    def _build_buttons(self) -> tuple[ttk.Button, ttk.Button]:
        frame = ttk.Frame(self, padding=(10, 0))
        frame.pack(fill="x")
        start = ttk.Button(frame, text="Start", command=self.start)
        stop = ttk.Button(frame, text="Stop", command=self.stop)
        start.pack(side="left")
        stop.pack(side="left", padx=8)
        stop.state(["disabled"])
        return start, stop

    def _build_table(self) -> ttk.Treeview:
        table = ttk.Treeview(self, columns=COLUMNS, show="headings", height=8)
        for column in COLUMNS:
            table.heading(column, text=column)
            table.column(column, width=110, anchor="center")
        table.pack(fill="both", expand=True, padx=10, pady=10)
        return table

    def _build_log(self) -> tk.Text:
        log = tk.Text(self, height=8, wrap="word")
        log.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        return log
