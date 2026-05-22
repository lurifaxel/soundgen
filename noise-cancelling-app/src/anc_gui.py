#!/usr/bin/env python3
from __future__ import annotations

import queue
import subprocess
import sys
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import ttk

import sounddevice as sd


ROOT = Path(__file__).resolve().parents[1]
NOISE_GENERATOR = ROOT / "src" / "noise_generator.py"
NOISE_CANCELLER = ROOT / "src" / "noise_canceller.py"


@dataclass
class ProcessHandle:
    name: str
    process: subprocess.Popen[str]
    log_prefix: str


def _device_label(index: int, device: dict) -> str:
    return f"[{index:02d}] {device['name']} (in={device['max_input_channels']}, out={device['max_output_channels']})"


def _safe_int(value: float | int) -> int:
    return int(round(float(value)))


class AncLabApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Noise Cancelling Lab")
        self.geometry("1320x920")
        self.minsize(1180, 820)

        self._processes: dict[str, ProcessHandle] = {}
        self._log_queue: queue.Queue[str] = queue.Queue()
        self._device_entries: list[tuple[int, str]] = []

        self._build_style()
        self._build_vars()
        self._build_layout()
        self._refresh_devices()
        self.after(100, self._pump_logs)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_style(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#f4efe6")
        style.configure("Card.TFrame", background="#fffdf9", relief="flat")
        style.configure("Header.TFrame", background="#17302d")
        style.configure("Header.TLabel", background="#17302d", foreground="#f4f1eb")
        style.configure("Title.TLabel", background="#17302d", foreground="#ffffff", font=("Helvetica", 22, "bold"))
        style.configure("Subtitle.TLabel", background="#17302d", foreground="#cce3dd", font=("Helvetica", 10))
        style.configure("Section.TLabel", background="#fffdf9", foreground="#18302d", font=("Helvetica", 13, "bold"))
        style.configure("TLabel", background="#f4efe6", foreground="#20322f")
        style.configure("TButton", padding=(10, 8))
        style.configure("TCheckbutton", background="#fffdf9")
        style.configure("TRadiobutton", background="#fffdf9")
        style.configure("TCombobox", padding=4)

    def _build_vars(self) -> None:
        self.generator_output = tk.StringVar()
        self.generator_mode = tk.StringVar(value="blend")
        self.generator_amplitude = tk.DoubleVar(value=0.2)
        self.generator_blend = tk.DoubleVar(value=0.65)
        self.generator_repeat = tk.DoubleVar(value=5.0)
        self.generator_lfo_hz = tk.DoubleVar(value=0.2)
        self.generator_lfo_depth = tk.DoubleVar(value=0.35)
        self.generator_seed = tk.IntVar(value=123)
        self.generator_sample_rate = tk.IntVar(value=48000)
        self.generator_block_size = tk.IntVar(value=512)
        self.generator_duration = tk.DoubleVar(value=0.0)
        self.generator_random_seed = tk.BooleanVar(value=True)

        self.anc_input = tk.StringVar()
        self.anc_output = tk.StringVar()
        self.anc_mode = tk.StringVar(value="tone")
        self.anc_duration = tk.DoubleVar(value=12.0)
        self.anc_frequency = tk.DoubleVar(value=120.0)
        self.anc_tone_amp = tk.DoubleVar(value=0.15)
        self.anc_anti_amp = tk.DoubleVar(value=0.12)
        self.anc_anti_phase = tk.DoubleVar(value=180.0)
        self.anc_sample_rate = tk.IntVar(value=48000)
        self.anc_disable_lms = tk.BooleanVar(value=False)
        self.anc_filter_len = tk.IntVar(value=256)
        self.anc_leak = tk.DoubleVar(value=1e-5)
        self.anc_output_limit = tk.DoubleVar(value=0.4)
        self.anc_profile_analysis = tk.DoubleVar(value=0.5)
        self.anc_profile_refresh = tk.DoubleVar(value=3.0)
        self.anc_delay_max = tk.IntVar(value=64)
        self.anc_reference_channel = tk.StringVar(value="")
        self.anc_error_channel = tk.IntVar(value=0)
        self.anc_hybrid_mix = tk.DoubleVar(value=0.8)
        self.anc_calibrate_phase = tk.BooleanVar(value=True)
        self.anc_tone_online = tk.BooleanVar(value=True)
        self.anc_tone_hillclimb = tk.BooleanVar(value=False)
        self.anc_tone_online_window = tk.DoubleVar(value=0.5)

        self.status_text = tk.StringVar(value="Ready.")
        self.device_text = tk.StringVar(value="")

    def _build_layout(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=(20, 18))
        header.pack(fill="x")
        ttk.Label(header, text="Noise Cancelling Lab", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Start and stop test noise separately from ANC, then tune the sliders by ear.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        body = ttk.Frame(self, padding=(16, 14))
        body.pack(fill="both", expand=True)

        left_container = ttk.Frame(body)
        left_container.pack(side="left", fill="y", padx=(0, 12))
        self.settings_canvas = tk.Canvas(left_container, width=420, highlightthickness=0, bg="#f4efe6")
        settings_scrollbar = ttk.Scrollbar(left_container, orient="vertical", command=self.settings_canvas.yview)
        self.settings_canvas.configure(yscrollcommand=settings_scrollbar.set)
        settings_scrollbar.pack(side="right", fill="y")
        self.settings_canvas.pack(side="left", fill="y", expand=False)
        self.settings_inner = ttk.Frame(self.settings_canvas)
        self.settings_window = self.settings_canvas.create_window((0, 0), window=self.settings_inner, anchor="nw")
        self.settings_inner.bind("<Configure>", self._on_settings_frame_configure)
        self.settings_canvas.bind("<Configure>", self._on_settings_canvas_configure)
        self.settings_canvas.bind("<Enter>", self._activate_settings_scroll)
        self.settings_canvas.bind("<Leave>", self._deactivate_settings_scroll)
        self.settings_inner.bind("<Enter>", self._activate_settings_scroll)
        self.settings_inner.bind("<Leave>", self._deactivate_settings_scroll)

        left = self.settings_inner
        right = ttk.Frame(body)
        right.pack(side="right", fill="both", expand=True)

        self._build_device_card(left)
        self._build_generator_card(left)
        self._build_anc_card(left)

        self._build_control_strip(right)
        self._build_log_card(right)

        status = ttk.Frame(self, padding=(16, 0, 16, 12))
        status.pack(fill="x")
        ttk.Label(status, textvariable=self.status_text).pack(side="left")
        ttk.Label(status, textvariable=self.device_text, justify="right").pack(side="right")

    def _activate_settings_scroll(self, _event: tk.Event) -> None:
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.bind_all("<Button-4>", self._on_mousewheel)
        self.bind_all("<Button-5>", self._on_mousewheel)

    def _deactivate_settings_scroll(self, _event: tk.Event) -> None:
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def _on_mousewheel(self, event: tk.Event) -> str | None:
        delta = 0
        if hasattr(event, "delta") and event.delta:
            delta = int(-1 * (event.delta / 120))
        elif getattr(event, "num", None) == 4:
            delta = -1
        elif getattr(event, "num", None) == 5:
            delta = 1
        if delta:
            self.settings_canvas.yview_scroll(delta, "units")
            return "break"
        return None

    def _on_settings_frame_configure(self, _event: tk.Event) -> None:
        self.settings_canvas.configure(scrollregion=self.settings_canvas.bbox("all"))

    def _on_settings_canvas_configure(self, event: tk.Event) -> None:
        self.settings_canvas.itemconfigure(self.settings_window, width=event.width)

    def _card(self, parent: tk.Widget, title: str) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=14)
        frame.pack(fill="x", pady=(0, 12))
        ttk.Label(frame, text=title, style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        return frame

    def _build_device_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Audio devices")
        ttk.Button(card, text="Refresh devices", command=self._refresh_devices).pack(anchor="w")
        self.device_combo = ttk.Combobox(card, textvariable=self.generator_output, state="readonly", width=44)
        self.device_combo.pack(fill="x", pady=(8, 6))
        self.device_combo.bind("<<ComboboxSelected>>", lambda _event: self._sync_device_selection())
        ttk.Label(
            card,
            text="Select an output device for test noise. ANC uses its own input/output selectors below.",
            wraplength=360,
        ).pack(anchor="w")

    def _build_generator_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Test noise generator")
        self._slider(card, "Amplitude", self.generator_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Pink blend", self.generator_blend, 0.0, 1.0, 0.01)
        self._slider(card, "Repeat seconds", self.generator_repeat, 0.0, 30.0, 0.5)
        self._slider(card, "LFO rate (Hz)", self.generator_lfo_hz, 0.0, 5.0, 0.05)
        self._slider(card, "LFO depth", self.generator_lfo_depth, 0.0, 1.0, 0.01)
        self._slider(card, "Seed", self.generator_seed, 0, 999999, 1, is_int=True)
        self._slider(card, "Duration cap (sec)", self.generator_duration, 0.0, 3600.0, 1.0)
        mode_row = ttk.Frame(card)
        mode_row.pack(fill="x", pady=(4, 2))
        ttk.Label(mode_row, text="Mode").pack(side="left")
        for label, value in (("White", "white"), ("Pink", "pink"), ("Blend", "blend")):
            ttk.Radiobutton(mode_row, text=label, value=value, variable=self.generator_mode).pack(side="left", padx=4)
        ttk.Checkbutton(card, text="Use deterministic seed", variable=self.generator_random_seed).pack(anchor="w", pady=(4, 8))
        btn_row = ttk.Frame(card)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Start noise", command=self.start_noise).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row, text="Stop noise", command=self.stop_noise).pack(side="left", expand=True, fill="x")

    def _build_anc_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Noise cancelling")
        device_row = ttk.Frame(card)
        device_row.pack(fill="x", pady=(0, 8))
        ttk.Label(device_row, text="Input").grid(row=0, column=0, sticky="w")
        self.anc_input_combo = ttk.Combobox(device_row, textvariable=self.anc_input, state="readonly", width=20)
        self.anc_input_combo.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        ttk.Label(device_row, text="Output").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.anc_output_combo = ttk.Combobox(device_row, textvariable=self.anc_output, state="readonly", width=20)
        self.anc_output_combo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(6, 0))
        device_row.columnconfigure(1, weight=1)

        mode_row = ttk.Frame(card)
        mode_row.pack(fill="x", pady=(0, 6))
        ttk.Label(mode_row, text="ANC mode").pack(side="left")
        for label, value in (("Tone", "tone"), ("Realtime", "realtime")):
            ttk.Radiobutton(mode_row, text=label, value=value, variable=self.anc_mode).pack(side="left", padx=4)

        self._slider(card, "Duration (sec)", self.anc_duration, 1.0, 120.0, 1.0)
        self._slider(card, "Frequency (Hz)", self.anc_frequency, 20.0, 500.0, 1.0)
        self._slider(card, "Tone amplitude", self.anc_tone_amp, 0.0, 1.0, 0.01)
        self._slider(card, "Anti amplitude", self.anc_anti_amp, 0.0, 1.0, 0.01)
        self._slider(card, "Anti phase (deg)", self.anc_anti_phase, 0.0, 360.0, 1.0)
        self._slider(card, "Filter length", self.anc_filter_len, 16, 1024, 1, is_int=True)
        self._slider(card, "Leak", self.anc_leak, 0.0, 0.001, 0.00001, precision=5)
        self._slider(card, "Output limit", self.anc_output_limit, 0.05, 1.0, 0.01)
        self._slider(card, "Profile analysis (sec)", self.anc_profile_analysis, 0.1, 2.0, 0.05)
        self._slider(card, "Profile refresh (sec)", self.anc_profile_refresh, 0.5, 10.0, 0.1)
        self._slider(card, "Delay max (samples)", self.anc_delay_max, 0, 256, 1, is_int=True)
        self._slider(card, "Hybrid mix", self.anc_hybrid_mix, 0.0, 1.0, 0.01)
        self._slider(card, "Tone online window (sec)", self.anc_tone_online_window, 0.1, 2.0, 0.05)
        self._slider(card, "Error channel", self.anc_error_channel, 0, 8, 1, is_int=True)
        ref_row = ttk.Frame(card)
        ref_row.pack(fill="x", pady=(4, 0))
        ttk.Label(ref_row, text="Reference channel").pack(side="left")
        ttk.Combobox(
            ref_row,
            textvariable=self.anc_reference_channel,
            values=["", "0", "1", "2", "3", "4", "5", "6", "7", "8"],
            state="readonly",
            width=6,
        ).pack(side="right")
        checks = ttk.Frame(card)
        checks.pack(fill="x", pady=(8, 6))
        ttk.Checkbutton(checks, text="Disable LMS", variable=self.anc_disable_lms).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(checks, text="Calibrate phase", variable=self.anc_calibrate_phase).grid(row=0, column=1, sticky="w", padx=(10, 0))
        ttk.Checkbutton(checks, text="Tone online tune", variable=self.anc_tone_online).grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Checkbutton(checks, text="Tone hillclimb", variable=self.anc_tone_hillclimb).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(4, 0))

        btn_row = ttk.Frame(card)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Start ANC", command=self.start_anc).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row, text="Stop ANC", command=self.stop_anc).pack(side="left", expand=True, fill="x")

    def _build_control_strip(self, parent: tk.Widget) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        card.pack(fill="x", pady=(0, 12))
        ttk.Label(card, text="Quick actions", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(card)
        row.pack(fill="x")
        ttk.Button(row, text="Start noise + ANC", command=self.start_both).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Stop all", command=self.stop_all).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Clear log", command=self.clear_log).pack(side="left")
        ttk.Label(
            card,
            text=(
                "Tip: if you want a direct by-ear comparison, keep the noise source and ANC on different output devices."
            ),
            wraplength=760,
        ).pack(anchor="w", pady=(10, 0))

    def _build_log_card(self, parent: tk.Widget) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Run log", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self.log_text = tk.Text(card, height=24, wrap="word", bg="#101916", fg="#d8f1e6", insertbackground="#ffffff")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

    def _slider(
        self,
        parent: ttk.Frame,
        label: str,
        variable: tk.Variable,
        minimum: float,
        maximum: float,
        resolution: float,
        *,
        is_int: bool = False,
        precision: int = 2,
    ) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)
        label_var = tk.StringVar()

        def refresh_label(_value: object | None = None) -> None:
            raw = variable.get()
            if is_int:
                label_var.set(f"{label}: {int(round(float(raw)))}")
            else:
                label_var.set(f"{label}: {float(raw):.{precision}f}")

        refresh_label()
        ttk.Label(row, textvariable=label_var).pack(anchor="w")
        if is_int:
            scale = tk.Scale(
                row,
                variable=variable,
                from_=minimum,
                to=maximum,
                resolution=resolution,
                orient="horizontal",
                showvalue=False,
                length=340,
                command=refresh_label,
                bg="#fffdf9",
                highlightthickness=0,
                troughcolor="#dfe8e5",
            )
        else:
            scale = tk.Scale(
                row,
                variable=variable,
                from_=minimum,
                to=maximum,
                resolution=resolution,
                orient="horizontal",
                showvalue=False,
                length=340,
                command=refresh_label,
                bg="#fffdf9",
                highlightthickness=0,
                troughcolor="#dfe8e5",
            )
        scale.pack(fill="x")

    def _refresh_devices(self) -> None:
        devices = sd.query_devices()
        self._device_entries = [(index, _device_label(index, device)) for index, device in enumerate(devices)]
        labels = [label for _, label in self._device_entries]
        self.device_combo["values"] = labels
        self.anc_input_combo["values"] = labels
        self.anc_output_combo["values"] = labels

        default_in = sd.default.device[0]
        default_out = sd.default.device[1]
        if self._device_entries:
            if default_out is None or default_out < 0:
                default_out = self._device_entries[0][0]
            if default_in is None or default_in < 0:
                default_in = self._device_entries[0][0]
            self._set_combobox_by_index(self.device_combo, default_out)
            self._set_combobox_by_index(self.anc_output_combo, default_out)
            self._set_combobox_by_index(self.anc_input_combo, default_in)
            self._sync_device_selection()
        self._log(f"Loaded {len(self._device_entries)} audio devices.")

    def _set_combobox_by_index(self, combo: ttk.Combobox, index: int) -> None:
        for device_index, label in self._device_entries:
            if device_index == index:
                combo.set(label)
                return

    def _selected_device_index(self, combo: ttk.Combobox) -> int | None:
        label = combo.get()
        for index, device_label in self._device_entries:
            if device_label == label:
                return index
        return None

    def _sync_device_selection(self) -> None:
        out_idx = self._selected_device_index(self.device_combo)
        self.device_text.set(f"Noise output: {out_idx if out_idx is not None else 'none'}")

    def _base_generator_cmd(self) -> list[str]:
        cmd = [sys.executable, str(NOISE_GENERATOR)]
        out_idx = self._selected_device_index(self.device_combo)
        if out_idx is not None:
            cmd.extend(["--output-device", str(out_idx)])
        cmd.extend(["--sample-rate", str(int(self.generator_sample_rate.get()))])
        cmd.extend(["--block-size", str(int(self.generator_block_size.get()))])
        cmd.extend(["--amplitude", str(float(self.generator_amplitude.get()))])
        cmd.extend(["--mode", self.generator_mode.get()])
        cmd.extend(["--blend", str(float(self.generator_blend.get()))])
        cmd.extend(["--repeat-seconds", str(float(self.generator_repeat.get()))])
        cmd.extend(["--lfo-hz", str(float(self.generator_lfo_hz.get()))])
        cmd.extend(["--lfo-depth", str(float(self.generator_lfo_depth.get()))])
        duration = float(self.generator_duration.get())
        if duration <= 0:
            duration = 3600.0
        cmd.extend(["--duration", str(duration)])
        if self.generator_random_seed.get():
            cmd.extend(["--seed", str(int(self.generator_seed.get()))])
        return cmd

    def _base_anc_cmd(self) -> list[str]:
        cmd = [sys.executable, str(NOISE_CANCELLER)]
        in_idx = self._selected_device_index(self.anc_input_combo)
        out_idx = self._selected_device_index(self.anc_output_combo)
        if in_idx is not None:
            cmd.extend(["--input-device", str(in_idx)])
        if out_idx is not None:
            cmd.extend(["--output-device", str(out_idx)])
        cmd.extend(["--mode", self.anc_mode.get()])
        cmd.extend(["--duration", str(float(self.anc_duration.get()))])
        cmd.extend(["--sample-rate", str(int(self.anc_sample_rate.get()))])
        cmd.extend(["--freq", str(float(self.anc_frequency.get()))])
        cmd.extend(["--tone-amp", str(float(self.anc_tone_amp.get()))])
        cmd.extend(["--anti-amp", str(float(self.anc_anti_amp.get()))])
        cmd.extend(["--anti-phase", str(float(self.anc_anti_phase.get()))])
        cmd.extend(["--realtime-filter-len", str(int(self.anc_filter_len.get()))])
        cmd.extend(["--realtime-leak", str(float(self.anc_leak.get()))])
        cmd.extend(["--realtime-output-limit", str(float(self.anc_output_limit.get()))])
        cmd.extend(["--realtime-profile-analysis-sec", str(float(self.anc_profile_analysis.get()))])
        cmd.extend(["--realtime-profile-refresh-sec", str(float(self.anc_profile_refresh.get()))])
        cmd.extend(["--realtime-delay-max-samples", str(int(self.anc_delay_max.get()))])
        cmd.extend(["--realtime-hybrid-mix", str(float(self.anc_hybrid_mix.get()))])
        cmd.extend(["--tone-online-window-sec", str(float(self.anc_tone_online_window.get()))])
        cmd.extend(["--error-channel", str(int(self.anc_error_channel.get()))])
        ref = self.anc_reference_channel.get().strip()
        if ref:
            cmd.extend(["--reference-channel", ref])
        if self.anc_disable_lms.get():
            cmd.append("--disable-lms")
        if self.anc_calibrate_phase.get() and self.anc_mode.get() == "tone":
            cmd.append("--calibrate-tone-phase")
        if self.anc_tone_hillclimb.get() and self.anc_mode.get() == "tone":
            cmd.append("--tone-hillclimb")
        elif self.anc_tone_online.get() and self.anc_mode.get() == "tone":
            cmd.append("--tone-online-tune")
        return cmd

    def start_noise(self) -> None:
        self._start_process("noise", self._base_generator_cmd(), "noise")

    def stop_noise(self) -> None:
        self._stop_process("noise")

    def start_anc(self) -> None:
        self._start_process("anc", self._base_anc_cmd(), "anc")

    def stop_anc(self) -> None:
        self._stop_process("anc")

    def start_both(self) -> None:
        self.start_noise()
        self.start_anc()

    def stop_all(self) -> None:
        self.stop_noise()
        self.stop_anc()

    def clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _start_process(self, key: str, cmd: list[str], label: str) -> None:
        if key in self._processes and self._processes[key].process.poll() is None:
            self._log(f"{label} already running.")
            return
        noise_out = self._selected_device_index(self.device_combo)
        anc_out = self._selected_device_index(self.anc_output_combo)
        same_output = noise_out is not None and anc_out is not None and noise_out == anc_out
        if key == "anc" and same_output and "noise" in self._processes and self._processes["noise"].process.poll() is None:
            self._log("Warning: noise generator and ANC are pointed at the same output device.")
        self._log(f"Starting {label}: {' '.join(cmd)}")
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=str(ROOT),
        )
        self._processes[key] = ProcessHandle(name=label, process=process, log_prefix=label)
        threading.Thread(target=self._drain_process, args=(key,), daemon=True).start()
        self._set_status()

    def _stop_process(self, key: str) -> None:
        handle = self._processes.get(key)
        if handle is None or handle.process.poll() is not None:
            self._log(f"{key} is not running.")
            self._set_status()
            return
        self._log(f"Stopping {handle.name}...")
        handle.process.terminate()
        try:
            handle.process.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            handle.process.kill()
        self._set_status()

    def _drain_process(self, key: str) -> None:
        handle = self._processes.get(key)
        if handle is None or handle.process.stdout is None:
            return
        for line in handle.process.stdout:
            self._log(f"[{handle.log_prefix}] {line.rstrip()}")
        handle.process.wait()
        self._log(f"{handle.name} exited with code {handle.process.returncode}.")
        self.after(0, self._set_status)

    def _pump_logs(self) -> None:
        while True:
            try:
                line = self._log_queue.get_nowait()
            except queue.Empty:
                break
            self.log_text.configure(state="normal")
            self.log_text.insert("end", line + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.after(120, self._pump_logs)

    def _log(self, message: str) -> None:
        self._log_queue.put(message)

    def _set_status(self) -> None:
        running = [name for name, handle in self._processes.items() if handle.process.poll() is None]
        if running:
            self.status_text.set("Running: " + ", ".join(sorted(running)))
        else:
            self.status_text.set("Ready.")

    def _on_close(self) -> None:
        for key in list(self._processes.keys()):
            self._stop_process(key)
        self.destroy()


def main() -> None:
    app = AncLabApp()
    app.mainloop()


if __name__ == "__main__":
    main()
