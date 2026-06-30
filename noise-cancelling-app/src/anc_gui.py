#!/usr/bin/env python3
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import time
import shutil
import tkinter as tk
import urllib.error
import urllib.request
from urllib.parse import quote
from dataclasses import dataclass
from pathlib import Path
from tkinter import messagebox, ttk

import sounddevice as sd

try:
    from src.phone_lab_preflight import format_preflight_result, run_phone_lab_preflight
    from src.phone_noise_lab import summarize_phone_noise_windows
except ImportError:  # pragma: no cover - keeps direct ``python src/noise_canceller.py --gui`` working
    from phone_lab_preflight import format_preflight_result, run_phone_lab_preflight
    from phone_noise_lab import summarize_phone_noise_windows


ROOT = Path(__file__).resolve().parents[1]
NOISE_GENERATOR = ROOT / "src" / "noise_generator.py"
NOISE_CANCELLER = ROOT / "src" / "noise_canceller.py"
TONE_PLAYER = ROOT / "src" / "tone_player.py"
PHONE_APP_DIR = ROOT / "mobile" / "phone-noise-source"
PHONE_METRO_PROJECT_URL = "http://127.0.0.1:8081"
QUIET_SPOT_RUN_DIR = ROOT / "runs" / "phone_quiet_spot_search"
PHONE_SOURCE_VISIBILITY_RUN_DIR = ROOT / "runs" / "phone_source_visibility_gui"
PHONE_SOURCE_AUTHORITY_RUN_DIR = ROOT / "runs" / "phone_source_authority_gui"
MANUAL_CANCELLATION_RUN_DIR = ROOT / "runs" / "manual_cancellation_gui"
EXPERIMENT_NOTES_DIR = ROOT / "docs" / "experiments"


def build_phone_app_launch_cmd(adb: str) -> list[str]:
    metro_bundle_url = "exp://127.0.0.1:8081"
    dev_url = "exp+phone-noise-source://expo-development-client/?url=" + quote(metro_bundle_url, safe="")
    return [
        adb,
        "shell",
        "am",
        "start",
        "-a",
        "android.intent.action.VIEW",
        "-d",
        dev_url,
    ]


def _macos_switch_audio_source_name() -> str | None:
    tool = shutil.which("SwitchAudioSource")
    return tool


def build_macos_output_route_cmd(tool: str, device_name: str) -> list[str]:
    return [tool, "-s", device_name]


def format_phone_tone_measurement_lines(stats: dict[str, object], frequency_hz: float) -> list[str]:
    before = stats.get("before", {})
    during = stats.get("during", {})
    tone_bin = float(during.get("tone_bin_hz", frequency_hz)) if isinstance(during, dict) else float(frequency_hz)
    tone_mag = float(during.get("tone_mag_db", 0.0)) if isinstance(during, dict) else 0.0
    before_tone_mag = float(before.get("tone_mag_db", 0.0)) if isinstance(before, dict) else 0.0
    tone_delta = float(stats.get("tone_mag_delta_db", tone_mag - before_tone_mag))
    before_rms = float(stats.get("before_rms_db", 0.0))
    during_rms = float(stats.get("during_rms_db", 0.0))
    wideband_delta = float(stats.get("wideband_delta_db", during_rms - before_rms))
    if tone_delta >= 25.0:
        tone_read = "the Mac mic clearly detected the requested tone frequency"
    elif tone_delta >= 10.0:
        tone_read = "the Mac mic detected the tone, but not strongly"
    elif tone_delta >= 3.0:
        tone_read = "the tone is only barely above the room/background at that frequency"
    else:
        tone_read = "the Mac mic did not meaningfully detect the tone"

    if wideband_delta >= 6.0:
        loudness_read = "the overall sound level rose clearly"
    elif wideband_delta >= 2.0:
        loudness_read = "the overall sound level rose a little"
    else:
        loudness_read = "the overall sound level barely changed"

    return [
        "Measured phone tone at Mac mic: "
        f"{float(frequency_hz):.1f} Hz request, {tone_bin:.1f} Hz measured bin, "
        f"tone_mag={tone_mag:.1f} dBFS, tone_vs_ambient={tone_delta:.1f} dB.",
        "Measured loudness proxy: "
        f"during_rms={during_rms:.1f} dBFS, ambient_rms={before_rms:.1f} dBFS, "
        f"wideband_delta={wideband_delta:.1f} dB. This is Mac-mic dBFS, not calibrated SPL.",
        f"Human read: {tone_read}, but {loudness_read}.",
    ]


def build_phone_source_visibility_cmd(
    *,
    output_device: int,
    source_frequency_hz: float,
    source_amplitude: float,
    mac_output_volume: int,
    server_url: str,
    warmup_sec: float,
    measure_sec: float,
    poll_sec: float,
    source_sample_rate: int,
    min_tone_delta_db: float,
    output_dir: Path = PHONE_SOURCE_VISIBILITY_RUN_DIR,
) -> list[str]:
    return [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_source_visibility.py"),
        "--server-url",
        server_url,
        "--source-output-device",
        str(int(output_device)),
        "--source-frequency-hz",
        str(float(source_frequency_hz)),
        "--source-amplitudes",
        str(float(source_amplitude)),
        "--source-sample-rate",
        str(int(source_sample_rate)),
        "--mac-output-volume",
        str(int(mac_output_volume)),
        "--warmup-sec",
        str(float(warmup_sec)),
        "--measure-sec",
        str(float(measure_sec)),
        "--poll-sec",
        str(float(poll_sec)),
        "--min-tone-delta-db",
        str(float(min_tone_delta_db)),
        "--output-dir",
        str(output_dir),
    ]


def build_phone_media_volume_cmd(*, server_url: str, steps_from_min: int) -> list[str]:
    return [
        sys.executable,
        str(ROOT / "scripts" / "set_phone_media_volume.py"),
        "--server-url",
        server_url,
        "--steps-from-min",
        str(int(steps_from_min)),
    ]


def build_phone_source_health_diagnostic_cmd(
    *,
    source_output_device: int,
    anti_output_device: int,
    server_url: str,
    health_frequency_hz: float,
    source_amplitude: float,
    anti_amplitude: float,
    output_dir: Path = PHONE_SOURCE_AUTHORITY_RUN_DIR,
) -> list[str]:
    return [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_source_authority.py"),
        "--health-diagnostic",
        "--server-url",
        server_url,
        "--source-output-device",
        str(int(source_output_device)),
        "--anti-output-device",
        str(int(anti_output_device)),
        "--health-frequency-hz",
        str(float(health_frequency_hz)),
        "--source-amplitude",
        str(float(source_amplitude)),
        "--anti-amplitude",
        str(float(anti_amplitude)),
        "--settle-sec",
        "0.5",
        "--health-segment-sec",
        "0.5",
        "--health-gap-sec",
        "0.25",
        "--health-probe-repeats",
        "1",
        "--health-round-gap-sec",
        "0.0",
        "--output-dir",
        str(output_dir),
    ]


def format_phone_live_monitor_lines(status: dict[str, object]) -> list[str]:
    mic = status.get("mic_meter", {}) if isinstance(status, dict) else {}
    if not isinstance(mic, dict):
        mic = {}
    raw_capture = mic.get("raw_audio_capture", {})
    if not isinstance(raw_capture, dict):
        raw_capture = {}
    low_frequency = mic.get("low_frequency_telemetry", {})
    if not isinstance(low_frequency, dict):
        low_frequency = {}
    target_tone = mic.get("target_tone_telemetry", {})
    if not isinstance(target_tone, dict):
        target_tone = {}

    def format_num(value: object, *, precision: int = 1) -> str:
        if isinstance(value, bool):
            return "True" if value else "False"
        if isinstance(value, (int, float)):
            return f"{float(value):.{precision}f}"
        if value is None:
            return "none"
        return str(value)

    lines = [
        "Phone mic monitor:",
        "  heartbeat: "
        f"screen={format_num(status.get('screen'), precision=0)} "
        f"connection_state={format_num(status.get('connection_state'), precision=0)} "
        f"playing={format_num(status.get('playing'), precision=0)} "
        f"updated_utc={format_num(status.get('updated_utc'), precision=0)}",
        "  meter: "
        f"ok={format_num(mic.get('ok'))} "
        f"fresh={format_num(mic.get('freshness_ok'))} "
        f"rms={format_num(mic.get('rms_dbfs'))} dBFS "
        f"peak={format_num(mic.get('peak_dbfs'))} dBFS "
        f"sample_rate={format_num(mic.get('sample_rate'), precision=0)}",
    ]
    if low_frequency:
        lines.append(
            "  low-frequency: "
            f"freq={format_num(low_frequency.get('frequency_hz'))} Hz "
            f"mag={format_num(low_frequency.get('magnitude_dbfs'))} dBFS "
            f"conf={format_num(low_frequency.get('confidence_db'))} dB "
            f"phase={format_num(low_frequency.get('phase_deg'))} deg"
        )
    if target_tone:
        lines.append(
            "  target-tone: "
            f"freq={format_num(target_tone.get('frequency_hz'))} Hz "
            f"target={format_num(target_tone.get('target_frequency_hz'))} Hz "
            f"mag={format_num(target_tone.get('magnitude_dbfs'))} dBFS "
            f"conf={format_num(target_tone.get('confidence_db'))} dB "
            f"phase={format_num(target_tone.get('phase_deg'))} deg"
        )
    if raw_capture:
        state = "uploaded" if raw_capture.get("uploaded") else "uploading" if raw_capture.get("uploading") else "armed" if raw_capture.get("armed") else "idle"
        lines.append(
            "  raw-capture: "
            f"id={format_num(raw_capture.get('capture_id'), precision=0)} "
            f"label={format_num(raw_capture.get('label'), precision=0)} "
            f"samples={format_num(raw_capture.get('sample_count'), precision=0)}/{format_num(raw_capture.get('target_sample_count'), precision=0)} "
            f"state={state} "
            f"wav={format_num(raw_capture.get('wav_path'), precision=0) if raw_capture.get('wav_path') else 'none'}"
        )
    return lines


def format_phone_live_monitor_summary(status: dict[str, object]) -> dict[str, str]:
    mic = status.get("mic_meter", {}) if isinstance(status, dict) else {}
    if not isinstance(mic, dict):
        mic = {}
    raw_capture = mic.get("raw_audio_capture", {})
    if not isinstance(raw_capture, dict):
        raw_capture = {}
    low_frequency = mic.get("low_frequency_telemetry", {})
    if not isinstance(low_frequency, dict):
        low_frequency = {}
    target_tone = mic.get("target_tone_telemetry", {})
    if not isinstance(target_tone, dict):
        target_tone = {}

    def format_num(value: object, *, precision: int = 1) -> str:
        if isinstance(value, bool):
            return "True" if value else "False"
        if isinstance(value, (int, float)):
            return f"{float(value):.{precision}f}"
        if value is None:
            return "none"
        return str(value)

    tone = target_tone if target_tone else low_frequency
    if isinstance(tone, dict) and tone:
        tone_text = (
            f"freq={format_num(tone.get('frequency_hz'))} Hz "
            f"mag={format_num(tone.get('magnitude_dbfs'))} dBFS "
            f"conf={format_num(tone.get('confidence_db'))} dB"
        )
        if tone.get("target_frequency_hz") is not None:
            tone_text += f" target={format_num(tone.get('target_frequency_hz'))} Hz"
        if tone.get("phase_deg") is not None:
            tone_text += f" phase={format_num(tone.get('phase_deg'))} deg"
    else:
        tone_text = "none"

    if raw_capture:
        state = "uploaded" if raw_capture.get("uploaded") else "uploading" if raw_capture.get("uploading") else "armed" if raw_capture.get("armed") else "idle"
        capture_text = (
            f"id={format_num(raw_capture.get('capture_id'), precision=0)} "
            f"state={state} "
            f"samples={format_num(raw_capture.get('sample_count'), precision=0)}/{format_num(raw_capture.get('target_sample_count'), precision=0)}"
        )
    else:
        capture_text = "none"

    return {
        "heartbeat": (
            f"screen={format_num(status.get('screen'), precision=0)} "
            f"connection={format_num(status.get('connection_state'), precision=0)} "
            f"playing={format_num(status.get('playing'), precision=0)} "
            f"updated={format_num(status.get('updated_utc'), precision=0)}"
        ),
        "meter": (
            f"ok={format_num(mic.get('ok'))} "
            f"fresh={format_num(mic.get('freshness_ok'))} "
            f"rms={format_num(mic.get('rms_dbfs'))} dBFS "
            f"peak={format_num(mic.get('peak_dbfs'))} dBFS "
            f"rate={format_num(mic.get('sample_rate'), precision=0)}"
        ),
        "tone": tone_text,
        "capture": capture_text,
    }


def format_phone_source_visibility_report_lines(report: dict[str, object]) -> list[str]:
    config = report.get("config", {})
    results = report.get("results", [])
    if not isinstance(config, dict):
        config = {}
    first_result = results[0] if isinstance(results, list) and results and isinstance(results[0], dict) else {}
    candidate = first_result.get("candidate", {}) if isinstance(first_result, dict) else {}
    source_name = str(config.get("source_output_device_name") or config.get("source_output_device_spec") or "unknown source")
    frequency_hz = float(config.get("source_frequency_hz", 0.0) or 0.0)
    amplitude = float(candidate.get("amplitude", 0.0) or 0.0)
    mac_volume = config.get("mac_output_volume")
    source_rms_dbfs = first_result.get("source_rms_dbfs")
    source_tone_dbfs = first_result.get("source_tone_mag_dbfs")
    ambient_rms_dbfs = first_result.get("ambient_rms_dbfs")
    ambient_tone_dbfs = first_result.get("ambient_tone_mag_dbfs")
    tone_delta_db = first_result.get("tone_delta_db")
    tone_confidence_db = first_result.get("source_tone_confidence_db")
    frequency_error_hz = first_result.get("frequency_error_hz")
    telemetry_fresh = first_result.get("telemetry_fresh")
    reject_reasons = first_result.get("reject_reasons")
    rms_delta_db = first_result.get("rms_delta_db")
    visible = first_result.get("visible")
    visible_amplitudes = report.get("visible_amplitudes", [])
    if isinstance(visible_amplitudes, list) and visible_amplitudes:
        visible_text = ", ".join(f"{float(value):.3f}" for value in visible_amplitudes if isinstance(value, (int, float)))
    else:
        visible_text = "none"

    def format_value(value: object, *, precision: int | None = None) -> str:
        if isinstance(value, bool):
            return "True" if value else "False"
        if isinstance(value, (int, float)):
            if precision is None:
                return f"{float(value)}"
            return f"{float(value):.{precision}f}"
        if value is None:
            return "none"
        if isinstance(value, list):
            return "; ".join(str(item) for item in value) if value else "none"
        return str(value)

    rows = [
        ("Source output device", source_name, None, "The selected Mac audio output device used for the source tone."),
        ("Probe frequency (Hz)", frequency_hz, 1, "The requested tone frequency sent to the speaker path."),
        ("Tone volume", amplitude, 3, "The generated tone amplitude before any system volume scaling."),
        ("Mac output volume", mac_volume, 0, "The Mac system output level applied to the speaker path."),
        ("Phone source RMS (dBFS)", source_rms_dbfs, 3, "Overall phone mic level during the source window."),
        ("Phone source tone (dBFS)", source_tone_dbfs, 3, "Target-band tone energy seen by the phone mic."),
        ("Ambient RMS (dBFS)", ambient_rms_dbfs, 3, "Overall phone mic level during the ambient window."),
        ("Ambient tone (dBFS)", ambient_tone_dbfs, 3, "Target-band tone energy during the ambient window."),
        ("Tone delta (dB)", tone_delta_db, 3, "Source tone minus ambient tone at the target frequency."),
        ("Tone confidence (dB)", tone_confidence_db, 3, "How much stronger the requested tone was than nearby bins."),
        ("Frequency error (Hz)", frequency_error_hz, 1, "Distance between the detected tone and the requested frequency."),
        ("Telemetry fresh", telemetry_fresh, None, "True means the phone telemetry advanced during the measurement window."),
        ("RMS delta (dB)", rms_delta_db, 3, "Source overall level minus ambient overall level."),
        ("Visible", visible, None, "True means the tone delta crossed the visibility threshold."),
        ("Reject reasons", reject_reasons, None, "Why the candidate failed the visibility gate."),
        ("Visible amplitudes", visible_text, None, "Source amplitudes that passed the threshold in this run."),
    ]
    name_width = max(len(label) for label, _value, _precision, _description in rows)
    value_width = max(
        len(format_value(value, precision=precision))
        for _label, value, precision, _description in rows
    )
    header = f"{'Name':<{name_width}} | {'Value':<{value_width}} | Description"
    separator = f"{'-' * name_width}-+-{'-' * value_width}-+-{'-' * 12}"
    return [
        "Speaker source probe results:",
        header,
        separator,
        *[
            f"{label:<{name_width}} | {format_value(value, precision=precision):<{value_width}} | {description}"
            for label, value, precision, description in rows
        ],
    ]


@dataclass
class ProcessHandle:
    name: str
    process: subprocess.Popen[str]
    log_prefix: str
    log_path: Path | None = None


def _device_label(index: int, device: dict) -> str:
    return f"[{index:02d}] {device['name']} (in={device['max_input_channels']}, out={device['max_output_channels']})"


def _safe_int(value: float | int) -> int:
    return int(round(float(value)))


def mousewheel_scroll_units(event: tk.Event) -> int:
    delta = getattr(event, "delta", 0) or 0
    if delta:
        if abs(delta) < 120:
            return -1 if delta > 0 else 1
        units = max(1, int(abs(delta) / 120))
        return -units if delta > 0 else units
    if getattr(event, "num", None) == 4:
        return -1
    if getattr(event, "num", None) == 5:
        return 1
    return 0


class AncLabApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Noise Cancelling Lab")
        self.geometry("1240x840")
        self.minsize(1120, 760)
        self._sidebar_wraplength = 300

        self._processes: dict[str, ProcessHandle] = {}
        self._process_meta: dict[str, dict[str, object]] = {}
        self._log_queue: queue.Queue[str] = queue.Queue()
        self._device_entries: list[tuple[int, str]] = []

        self._build_style()
        self._build_vars()
        self._build_layout()
        self._refresh_devices()
        self.load_quiet_spot_preset()
        self.after(300, self._auto_start_phone_demo)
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
        style.configure("Title.TLabel", background="#17302d", foreground="#ffffff", font=("Helvetica", 20, "bold"))
        style.configure("Subtitle.TLabel", background="#17302d", foreground="#cce3dd", font=("Helvetica", 10))
        style.configure("Section.TLabel", background="#fffdf9", foreground="#18302d", font=("Helvetica", 12, "bold"))
        style.configure("TLabel", background="#f4efe6", foreground="#20322f")
        style.configure("TButton", padding=(8, 6))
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

        self.phone_lab_port = tk.IntVar(value=8765)
        self.phone_lab_public_url = tk.StringVar(value="http://127.0.0.1:8765")
        self.phone_lab_frequency = tk.DoubleVar(value=1000.0)
        self.phone_lab_amplitude = tk.DoubleVar(value=0.2)
        self.phone_lab_duration = tk.DoubleVar(value=10.0)
        self.phone_lab_sample_rate = tk.IntVar(value=48000)
        self.phone_media_volume_steps_from_min = tk.IntVar(value=10)
        self.phone_source_probe_output = tk.StringVar()
        self.phone_source_probe_frequency = tk.DoubleVar(value=140.0)
        self.phone_source_probe_amplitude = tk.DoubleVar(value=0.06)
        self.phone_source_probe_mac_volume = tk.IntVar(value=70)
        self.phone_source_probe_warmup = tk.DoubleVar(value=0.5)
        self.phone_source_probe_measure = tk.DoubleVar(value=1.5)
        self.phone_source_probe_poll = tk.DoubleVar(value=0.25)
        self.phone_source_probe_min_tone_delta = tk.DoubleVar(value=6.0)
        self.phone_source_probe_sample_rate = tk.IntVar(value=44100)
        self.phone_source_probe_target_delta = tk.DoubleVar(value=6.0)
        self.phone_source_probe_raw_capture_sec = tk.DoubleVar(value=1.5)
        self.phone_source_probe_monitor_poll = tk.DoubleVar(value=0.5)
        self.quiet_spot_source_output = tk.StringVar()
        self.quiet_spot_anti_output = tk.StringVar()
        self.quiet_spot_source_frequency = tk.DoubleVar(value=140.0)
        self.quiet_spot_source_amplitude = tk.DoubleVar(value=0.16)
        self.quiet_spot_target_reduction = tk.DoubleVar(value=6.0)
        self.quiet_spot_required_sec = tk.DoubleVar(value=10.0)
        self.phone_source_probe_status = tk.StringVar(value="Speaker source probe not started.")
        self.phone_source_probe_monitor_status = tk.StringVar(value="Phone mic monitor stopped.")
        self.phone_source_probe_capture_status = tk.StringVar(value="No phone raw capture yet.")
        self.phone_source_probe_health_status = tk.StringVar(value="Quick source health check not started.")
        self.quiet_spot_status = tk.StringVar(value="Quiet-spot demo not started.")
        self.phone_source_probe_live_monitor = tk.BooleanVar(value=False)

        self.anc_input = tk.StringVar()
        self.anc_output = tk.StringVar()
        self.anc_mode = tk.StringVar(value="phone_reference")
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

        self.manual_source_output = tk.StringVar()
        self.manual_anti_output = tk.StringVar()
        self.manual_frequency = tk.DoubleVar(value=140.0)
        self.manual_source_amplitude = tk.DoubleVar(value=0.12)
        self.manual_source_phase = tk.DoubleVar(value=0.0)
        self.manual_anti_amplitude = tk.DoubleVar(value=0.06)
        self.manual_anti_phase = tk.DoubleVar(value=180.0)
        self.manual_sample_rate = tk.IntVar(value=48000)
        self.manual_block_size = tk.IntVar(value=256)
        self.manual_capture_sec = tk.DoubleVar(value=5.0)
        self.manual_status = tk.StringVar(value="Manual cancellation session stopped.")
        self.manual_db_status = tk.StringVar(value="Phone dBFS: monitor stopped.")
        self._manual_restart_after_id: str | None = None
        self._manual_session_dir: Path | None = None

        self.experiment_root = tk.StringVar(value="All experiment artifacts")
        self.experiment_status = tk.StringVar(value="Select an experiment or artifact.")
        self._experiment_artifact_paths: list[Path] = []

        self.status_text = tk.StringVar(value="Ready.")
        self.device_text = tk.StringVar(value="")

    def _build_layout(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=(20, 18))
        header.pack(fill="x")
        ttk.Label(header, text="Noise Cancelling Lab", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Tabbed controls keep experiments focused while the live log stays visible on the right.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        body = ttk.Frame(self, padding=(14, 12))
        body.pack(fill="both", expand=True)

        left_container = ttk.Frame(body)
        left_container.pack(side="left", fill="both", expand=False, padx=(0, 12))
        left_container.configure(width=430)
        left_container.pack_propagate(False)

        self.settings_notebook = ttk.Notebook(left_container)
        self.settings_notebook.pack(fill="both", expand=True)
        self._tab_frames: dict[str, ttk.Frame] = {}

        setup_tab = self._scrollable_tab("Setup")
        source_tab = self._scrollable_tab("Sources")
        manual_tab = self._scrollable_tab("Manual cancel")
        anc_tab = self._scrollable_tab("ANC")
        history_tab = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(history_tab, text="Past experiments")

        right = ttk.Frame(body)
        right.pack(side="right", fill="both", expand=True)

        self._build_device_card(setup_tab)
        self._build_phone_lab_card(setup_tab)
        self._build_control_strip(setup_tab)

        self._build_phone_source_probe_card(source_tab)
        self._build_quiet_spot_card(source_tab)
        self._build_generator_card(source_tab)

        self._build_manual_cancellation_card(manual_tab)
        self._build_anc_card(anc_tab)
        self._build_experiment_browser(history_tab)

        self._build_phone_live_monitor_card(right)
        self._build_log_card(right)

        status = ttk.Frame(self, padding=(16, 0, 16, 12))
        status.pack(fill="x")
        ttk.Label(status, textvariable=self.status_text).pack(side="left")
        ttk.Label(status, textvariable=self.device_text, justify="right").pack(side="right")

    def _scrollable_tab(self, title: str) -> ttk.Frame:
        outer = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(outer, text=title)
        canvas = tk.Canvas(outer, width=410, highlightthickness=0, bg="#f4efe6")
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = ttk.Frame(canvas)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _event, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.bind("<Configure>", lambda event, c=canvas, w=window: c.itemconfigure(w, width=event.width))
        canvas.bind("<Enter>", lambda _event, c=canvas: self._activate_canvas_scroll(c))
        canvas.bind("<Leave>", self._deactivate_settings_scroll)
        inner.bind("<Enter>", lambda _event, c=canvas: self._activate_canvas_scroll(c))
        inner.bind("<Leave>", self._deactivate_settings_scroll)
        return inner

    def _activate_canvas_scroll(self, canvas: tk.Canvas) -> None:
        self.settings_canvas = canvas
        self._activate_settings_scroll(None)  # type: ignore[arg-type]

    def _activate_settings_scroll(self, _event: tk.Event) -> None:
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.bind_all("<Button-4>", self._on_mousewheel)
        self.bind_all("<Button-5>", self._on_mousewheel)

    def _deactivate_settings_scroll(self, _event: tk.Event) -> None:
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def _on_mousewheel(self, event: tk.Event) -> str | None:
        delta = mousewheel_scroll_units(event)
        if delta:
            self.settings_canvas.yview_scroll(delta, "units")
            return "break"
        return None

    def _on_settings_frame_configure(self, _event: tk.Event) -> None:
        self.settings_canvas.configure(scrollregion=self.settings_canvas.bbox("all"))

    def _on_settings_canvas_configure(self, event: tk.Event) -> None:
        self.settings_canvas.itemconfigure(self.settings_window, width=event.width)

    def _card(self, parent: tk.Widget, title: str) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=12)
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
            wraplength=self._sidebar_wraplength,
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

    def _build_phone_lab_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Phone tone source")
        ttk.Label(
            card,
            text="Start the phone lab server, then send play_tone / stop commands to the connected phone.",
            wraplength=self._sidebar_wraplength,
        ).pack(anchor="w", pady=(0, 8))
        self._slider(card, "Tone frequency (Hz)", self.phone_lab_frequency, 80.0, 2000.0, 1.0)
        self._slider(card, "Tone amplitude", self.phone_lab_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Tone duration (sec)", self.phone_lab_duration, 0.25, 20.0, 0.25)
        self._slider(card, "Sample rate", self.phone_lab_sample_rate, 8000, 96000, 1000, is_int=True)
        self._slider(card, "Media volume steps from min", self.phone_media_volume_steps_from_min, 0, 15, 1, is_int=True)
        url_row = ttk.Frame(card)
        url_row.pack(fill="x", pady=(4, 2))
        ttk.Label(url_row, text="Public phone URL").pack(anchor="w")
        ttk.Entry(url_row, textvariable=self.phone_lab_public_url).pack(fill="x", pady=(4, 0))
        port_row = ttk.Frame(card)
        port_row.pack(fill="x", pady=(6, 8))
        ttk.Label(port_row, text="Server port").pack(side="left")
        ttk.Spinbox(port_row, from_=1024, to=65535, textvariable=self.phone_lab_port, width=8).pack(side="right")
        btn_row = ttk.Frame(card)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Start phone server", command=self.start_phone_server).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row, text="Play tone", command=self.play_phone_tone).pack(side="left", expand=True, fill="x")
        btn_row2 = ttk.Frame(card)
        btn_row2.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row2, text="Stop tone", command=self.stop_phone_tone).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row2, text="Set media volume", command=self.run_phone_media_volume_calibration).pack(side="left", expand=True, fill="x")
        btn_row3 = ttk.Frame(card)
        btn_row3.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row3, text="Stop phone server", command=self.stop_phone_server).pack(side="left", expand=True, fill="x")

    def _build_phone_source_probe_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Speaker source probe")
        ttk.Label(
            card,
            text="Pick JBL Flip 5 or MacBook Pro Speakers, set tone volume and Mac output volume, then watch the phone mic while the tone plays.",
            wraplength=self._sidebar_wraplength,
        ).pack(anchor="w", pady=(0, 8))
        source_row = ttk.Frame(card)
        source_row.pack(fill="x", pady=(0, 4))
        ttk.Label(source_row, text="Probe output").pack(side="left")
        self.phone_source_probe_combo = ttk.Combobox(
            source_row,
            textvariable=self.phone_source_probe_output,
            state="readonly",
            width=24,
        )
        self.phone_source_probe_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))
        self._slider(card, "Probe frequency (Hz)", self.phone_source_probe_frequency, 80.0, 300.0, 1.0)
        self._slider(card, "Tone volume", self.phone_source_probe_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Mac output volume", self.phone_source_probe_mac_volume, 0, 100, 1, is_int=True)
        self._slider(card, "Warmup (sec)", self.phone_source_probe_warmup, 0.0, 5.0, 0.25)
        self._slider(card, "Measure (sec)", self.phone_source_probe_measure, 0.5, 5.0, 0.25)
        self._slider(card, "Poll (sec)", self.phone_source_probe_poll, 0.1, 1.0, 0.05)
        self._slider(card, "Visible threshold (dB)", self.phone_source_probe_min_tone_delta, 0.0, 12.0, 0.1, precision=1)
        self._slider(card, "Target source delta (dB)", self.phone_source_probe_target_delta, 0.0, 20.0, 0.1, precision=1)
        self._slider(card, "Raw capture (sec)", self.phone_source_probe_raw_capture_sec, 0.5, 5.0, 0.25)
        self._slider(card, "Monitor poll (sec)", self.phone_source_probe_monitor_poll, 0.1, 2.0, 0.1)
        self._slider(card, "Sample rate", self.phone_source_probe_sample_rate, 8000, 96000, 1000, is_int=True)
        route_row = ttk.Frame(card)
        route_row.pack(fill="x", pady=(6, 0))
        ttk.Button(route_row, text="Route Mac to JBL Flip 5", command=self.route_mac_output_to_jbl).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(route_row, text="Route Mac to MacBook speakers", command=self.route_mac_output_to_macbook).pack(side="left", expand=True, fill="x")
        ttk.Label(card, textvariable=self.phone_source_probe_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(6, 2))
        ttk.Label(card, textvariable=self.phone_source_probe_monitor_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(0, 2))
        ttk.Label(card, textvariable=self.phone_source_probe_capture_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(0, 2))
        ttk.Label(card, textvariable=self.phone_source_probe_health_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(0, 6))
        btn_row = ttk.Frame(card)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Probe phone dB", command=self.run_phone_source_probe).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row, text="Quick health check", command=self.run_phone_source_health_check).pack(side="left", expand=True, fill="x")
        btn_row2 = ttk.Frame(card)
        btn_row2.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row2, text="Start live monitor", command=self.start_phone_source_live_monitor).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row2, text="Stop monitor", command=self.stop_phone_source_live_monitor).pack(side="left", expand=True, fill="x")
        btn_row3 = ttk.Frame(card)
        btn_row3.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row3, text="Record phone audio", command=self.record_phone_source_audio).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row3, text="Play last capture", command=self.play_last_phone_source_capture).pack(side="left", expand=True, fill="x")
        btn_row4 = ttk.Frame(card)
        btn_row4.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row4, text="Open capture dir", command=self.open_phone_source_capture_dir).pack(side="left", expand=True, fill="x")

    def _build_quiet_spot_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Quiet-spot demo")
        ttk.Label(
            card,
            text="Run or reload the proven JBL Flip 5 + MacBook Pro Speakers + Android phone mic demo from one place.",
            wraplength=self._sidebar_wraplength,
        ).pack(anchor="w", pady=(0, 8))

        source_row = ttk.Frame(card)
        source_row.pack(fill="x", pady=(0, 4))
        ttk.Label(source_row, text="Source output").pack(side="left")
        self.quiet_spot_source_combo = ttk.Combobox(source_row, textvariable=self.quiet_spot_source_output, state="readonly", width=24)
        self.quiet_spot_source_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))

        anti_row = ttk.Frame(card)
        anti_row.pack(fill="x", pady=(0, 4))
        ttk.Label(anti_row, text="Anti output").pack(side="left")
        self.quiet_spot_anti_combo = ttk.Combobox(anti_row, textvariable=self.quiet_spot_anti_output, state="readonly", width=24)
        self.quiet_spot_anti_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))

        self._slider(card, "Source frequency (Hz)", self.quiet_spot_source_frequency, 80.0, 300.0, 1.0)
        self._slider(card, "Source amplitude", self.quiet_spot_source_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Success threshold (dB)", self.quiet_spot_target_reduction, 0.0, 12.0, 0.1, precision=1)
        self._slider(card, "Success duration (sec)", self.quiet_spot_required_sec, 1.0, 30.0, 1.0)
        ttk.Label(card, textvariable=self.quiet_spot_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(6, 6))

        btn_row = ttk.Frame(card)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Load 140 Hz preset", command=self.load_quiet_spot_preset).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row, text="Run quiet-spot demo", command=self.run_quiet_spot_demo).pack(side="left", expand=True, fill="x")
        btn_row2 = ttk.Frame(card)
        btn_row2.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row2, text="Replay best candidate", command=self.replay_best_quiet_spot_candidate).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row2, text="Stop demo", command=self.stop_quiet_spot_demo).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(btn_row2, text="Open report dir", command=self.open_quiet_spot_report_dir).pack(side="left", expand=True, fill="x")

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
        for label, value in (("Tone", "tone"), ("Phone ref", "phone_reference"), ("Realtime", "realtime")):
            ttk.Radiobutton(mode_row, text=label, value=value, variable=self.anc_mode).pack(side="left", padx=4)

        phone_ref_row = ttk.Frame(card)
        phone_ref_row.pack(fill="x", pady=(0, 6))
        ttk.Label(phone_ref_row, text="Phone server URL").pack(anchor="w")
        ttk.Entry(phone_ref_row, textvariable=self.phone_lab_public_url).pack(fill="x", pady=(4, 0))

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

    def _build_manual_cancellation_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Manual tone cancellation")
        ttk.Label(
            card,
            text="Start a source tone and a separate anti-tone, then tweak magnitude and phase while watching phone dBFS.",
            wraplength=self._sidebar_wraplength,
        ).pack(anchor="w", pady=(0, 8))
        source_row = ttk.Frame(card)
        source_row.pack(fill="x", pady=(0, 4))
        ttk.Label(source_row, text="Source output").pack(side="left")
        self.manual_source_combo = ttk.Combobox(source_row, textvariable=self.manual_source_output, state="readonly", width=24)
        self.manual_source_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))
        anti_row = ttk.Frame(card)
        anti_row.pack(fill="x", pady=(0, 4))
        ttk.Label(anti_row, text="Anti output").pack(side="left")
        self.manual_anti_combo = ttk.Combobox(anti_row, textvariable=self.manual_anti_output, state="readonly", width=24)
        self.manual_anti_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))
        self._slider(card, "Designated tone (Hz)", self.manual_frequency, 60.0, 500.0, 1.0)
        self._slider(card, "Source magnitude", self.manual_source_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Source phase (deg)", self.manual_source_phase, 0.0, 360.0, 1.0)
        self._slider(card, "Anti magnitude", self.manual_anti_amplitude, 0.0, 1.0, 0.01)
        self._slider(card, "Anti phase (deg)", self.manual_anti_phase, 0.0, 360.0, 1.0)
        self._slider(card, "Sample rate", self.manual_sample_rate, 8000, 96000, 1000, is_int=True)
        self._slider(card, "Raw capture sec", self.manual_capture_sec, 0.5, 20.0, 0.5)
        for var in (self.manual_frequency, self.manual_source_amplitude, self.manual_source_phase, self.manual_anti_amplitude, self.manual_anti_phase):
            var.trace_add("write", lambda *_args: self._schedule_manual_tone_restart())
        ttk.Label(card, textvariable=self.manual_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(6, 2))
        ttk.Label(card, textvariable=self.manual_db_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(0, 6))
        row = ttk.Frame(card)
        row.pack(fill="x")
        ttk.Button(row, text="Start source", command=self.start_manual_source_tone).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(row, text="Start anti-noise", command=self.start_manual_anti_tone).pack(side="left", expand=True, fill="x")
        row2 = ttk.Frame(card)
        row2.pack(fill="x", pady=(6, 0))
        ttk.Button(row2, text="Start session", command=self.start_manual_cancellation_session).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(row2, text="Stop session", command=self.stop_manual_cancellation_session).pack(side="left", expand=True, fill="x")
        row3 = ttk.Frame(card)
        row3.pack(fill="x", pady=(6, 0))
        ttk.Button(row3, text="Record phone audio", command=self.record_manual_phone_audio).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(row3, text="Play last capture", command=self.play_last_phone_source_capture).pack(side="left", expand=True, fill="x")

    def _build_experiment_browser(self, parent: tk.Widget) -> None:
        top = ttk.Frame(parent, padding=10)
        top.pack(fill="both", expand=True)
        ttk.Label(top, text="Past experiments", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Button(top, text="Refresh experiments", command=self.refresh_experiments).pack(anchor="w", pady=(0, 8))
        paned = ttk.PanedWindow(top, orient="vertical")
        paned.pack(fill="both", expand=True)
        lists = ttk.Frame(paned)
        paned.add(lists, weight=1)
        self.experiment_list = tk.Listbox(lists, height=8, exportselection=False)
        self.experiment_list.pack(side="left", fill="both", expand=True)
        exp_scroll = ttk.Scrollbar(lists, orient="vertical", command=self.experiment_list.yview)
        self.experiment_list.configure(yscrollcommand=exp_scroll.set)
        exp_scroll.pack(side="right", fill="y")
        self.experiment_list.bind("<<ListboxSelect>>", lambda _event: self._load_selected_experiment())
        artifacts = ttk.Frame(paned)
        paned.add(artifacts, weight=1)
        self.artifact_list = tk.Listbox(artifacts, height=8, exportselection=False)
        self.artifact_list.pack(side="left", fill="both", expand=True)
        art_scroll = ttk.Scrollbar(artifacts, orient="vertical", command=self.artifact_list.yview)
        self.artifact_list.configure(yscrollcommand=art_scroll.set)
        art_scroll.pack(side="right", fill="y")
        self.artifact_list.bind("<<ListboxSelect>>", lambda _event: self._preview_selected_artifact())
        viewer_frame = ttk.Frame(top)
        viewer_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.experiment_viewer = tk.Text(viewer_frame, height=12, wrap="word", bg="#fffdf9", fg="#20322f", font=("Menlo", 10))
        self.experiment_viewer.pack(side="left", fill="both", expand=True)
        view_scroll = ttk.Scrollbar(viewer_frame, orient="vertical", command=self.experiment_viewer.yview)
        self.experiment_viewer.configure(yscrollcommand=view_scroll.set)
        view_scroll.pack(side="right", fill="y")
        buttons = ttk.Frame(top)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Play selected audio", command=self.play_selected_artifact).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(buttons, text="Open selected", command=self.open_selected_artifact).pack(side="left", expand=True, fill="x")
        ttk.Label(top, textvariable=self.experiment_status, wraplength=self._sidebar_wraplength).pack(anchor="w", pady=(6, 0))
        self.refresh_experiments()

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
            wraplength=680,
        ).pack(anchor="w", pady=(10, 0))

    def _build_phone_live_monitor_card(self, parent: tk.Widget) -> None:
        card = self._card(parent, "Live phone measurement")
        ttk.Label(
            card,
            text="This updates while the monitor runs. It stays separate from the log.",
            wraplength=680,
        ).pack(anchor="w", pady=(0, 8))

        self.phone_live_monitor_state = tk.StringVar(value="Stopped.")
        self.phone_live_monitor_heartbeat = tk.StringVar(value="screen=none connection=none playing=none updated=none")
        self.phone_live_monitor_meter = tk.StringVar(value="ok=none fresh=none rms=none dBFS peak=none dBFS rate=none")
        self.phone_live_monitor_tone = tk.StringVar(value="none")
        self.phone_live_monitor_capture = tk.StringVar(value="none")

        table = ttk.Frame(card)
        table.pack(fill="x")
        for row_index, (label, variable) in enumerate(
            (
                ("State", self.phone_live_monitor_state),
                ("Heartbeat", self.phone_live_monitor_heartbeat),
                ("Meter", self.phone_live_monitor_meter),
                ("Tone", self.phone_live_monitor_tone),
                ("Capture", self.phone_live_monitor_capture),
            )
        ):
            ttk.Label(table, text=label).grid(row=row_index, column=0, sticky="nw", padx=(0, 10), pady=2)
            ttk.Label(table, textvariable=variable, wraplength=680, justify="left").grid(
                row=row_index, column=1, sticky="nw", pady=2
            )
        table.columnconfigure(1, weight=1)

    def _build_log_card(self, parent: tk.Widget) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Run log", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        log_frame = ttk.Frame(card)
        log_frame.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_frame,
            height=18,
            wrap="word",
            bg="#101916",
            fg="#d8f1e6",
            insertbackground="#ffffff",
            font=("Menlo", 10),
            padx=8,
            pady=6,
        )
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")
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
        if hasattr(self, "phone_source_probe_combo"):
            self.phone_source_probe_combo["values"] = labels
        if hasattr(self, "quiet_spot_source_combo"):
            self.quiet_spot_source_combo["values"] = labels
        if hasattr(self, "quiet_spot_anti_combo"):
            self.quiet_spot_anti_combo["values"] = labels
        if hasattr(self, "manual_source_combo"):
            self.manual_source_combo["values"] = labels
        if hasattr(self, "manual_anti_combo"):
            self.manual_anti_combo["values"] = labels

        default_in = sd.default.device[0]
        default_out = sd.default.device[1]
        speaker_index = self._find_device_index_by_hint("macbook", "pro speakers")
        if self._device_entries:
            if speaker_index >= 0:
                default_out = speaker_index
            elif default_out is None or default_out < 0:
                default_out = self._device_entries[0][0]
            if default_in is None or default_in < 0:
                default_in = self._device_entries[0][0]
            self._set_combobox_by_index(self.device_combo, default_out)
            self._set_combobox_by_index(self.anc_output_combo, default_out)
            self._set_combobox_by_index(self.anc_input_combo, default_in)
            self._set_phone_source_probe_device_defaults()
            self._set_quiet_spot_device_defaults()
            self._set_manual_device_defaults()
            self._ensure_human_audible_default_output(speaker_index)
            self._sync_device_selection()
        self._log(f"Loaded {len(self._device_entries)} audio devices.")

    def _set_combobox_by_index(self, combo: ttk.Combobox, index: int) -> None:
        if index < 0:
            return
        for device_index, label in self._device_entries:
            if device_index == index:
                combo.set(label)
                return

    def _find_device_index_by_hint(self, *needles: str) -> int:
        lowered_needles = [needle.lower() for needle in needles if needle]
        for index, label in self._device_entries:
            lowered_label = label.lower()
            if all(needle in lowered_label for needle in lowered_needles):
                return index
        return -1

    def _ensure_human_audible_default_output(self, speaker_index: int) -> None:
        if speaker_index < 0:
            return
        self._set_macos_output_device("MacBook Pro Speakers")

    def _set_macos_output_device(self, device_name: str) -> None:
        tool = _macos_switch_audio_source_name()
        if tool is None:
            self._log("SwitchAudioSource not found; leaving the Mac output route unchanged.")
            return
        try:
            result = subprocess.run(
                build_macos_output_route_cmd(tool, device_name),
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=10.0,
                check=True,
            )
            detail = (result.stdout or result.stderr or "ok").strip()
            self._log(f"Set Mac system output to {device_name} ({detail})")
        except subprocess.CalledProcessError as exc:
            detail = (exc.stdout or exc.stderr or str(exc)).strip()
            self._log(f"Could not set Mac system output to {device_name}: {detail}")
        except Exception as exc:  # pragma: no cover - defensive startup path
            self._log(f"Could not set Mac system output to {device_name}: {exc}")

    def _set_quiet_spot_device_defaults(self) -> None:
        source_index = self._find_device_index_by_hint("jbl", "flip")
        anti_index = self._find_device_index_by_hint("macbook", "pro speakers")
        self.quiet_spot_source_output.set("")
        self.quiet_spot_anti_output.set("")
        if source_index >= 0:
            self._set_combobox_by_index(self.quiet_spot_source_combo, source_index)
        if anti_index >= 0:
            self._set_combobox_by_index(self.quiet_spot_anti_combo, anti_index)
        if source_index < 0 and anti_index >= 0:
            self.quiet_spot_status.set(
                "JBL Flip 5 is not visible to macOS right now. Reconnect it before running the best-result quiet-spot demo."
            )

    def _set_manual_device_defaults(self) -> None:
        source_index = self._find_device_index_by_hint("jbl", "flip")
        anti_index = self._find_device_index_by_hint("macbook", "pro speakers")
        if source_index < 0:
            source_index = self._find_device_index_by_hint("macbook", "pro speakers")
        if anti_index < 0 and self._device_entries:
            anti_index = self._device_entries[0][0]
        if source_index >= 0 and hasattr(self, "manual_source_combo"):
            self._set_combobox_by_index(self.manual_source_combo, source_index)
        if anti_index >= 0 and hasattr(self, "manual_anti_combo"):
            self._set_combobox_by_index(self.manual_anti_combo, anti_index)

    def _set_phone_source_probe_device_defaults(self) -> None:
        source_index = self._find_device_index_by_hint("jbl", "flip")
        if source_index < 0:
            source_index = self._find_device_index_by_hint("macbook", "pro speakers")
        if source_index < 0 and self._device_entries:
            source_index = self._device_entries[0][0]
        if source_index >= 0 and hasattr(self, "phone_source_probe_combo"):
            self._set_combobox_by_index(self.phone_source_probe_combo, source_index)

    def _selected_device_index(self, combo: ttk.Combobox) -> int | None:
        label = combo.get()
        for index, device_label in self._device_entries:
            if device_label == label:
                return index
        return None

    def _sync_device_selection(self) -> None:
        out_idx = self._selected_device_index(self.device_combo)
        self.device_text.set(f"Noise output: {out_idx if out_idx is not None else 'none'}")

    def _phone_source_probe_cmd(self) -> tuple[list[str], Path]:
        source_idx = self._selected_device_index(self.phone_source_probe_combo)
        if source_idx is None:
            raise RuntimeError("phone source probe needs an output device selected")
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        cmd = build_phone_source_visibility_cmd(
            output_device=source_idx,
            source_frequency_hz=float(self.phone_source_probe_frequency.get()),
            source_amplitude=float(self.phone_source_probe_amplitude.get()),
            mac_output_volume=int(self.phone_source_probe_mac_volume.get()),
            server_url=server_url,
            warmup_sec=float(self.phone_source_probe_warmup.get()),
            measure_sec=float(self.phone_source_probe_measure.get()),
            poll_sec=float(self.phone_source_probe_poll.get()),
            source_sample_rate=int(self.phone_source_probe_sample_rate.get()),
            min_tone_delta_db=float(self.phone_source_probe_min_tone_delta.get()),
            output_dir=PHONE_SOURCE_VISIBILITY_RUN_DIR,
        )
        return cmd, PHONE_SOURCE_VISIBILITY_RUN_DIR

    def _phone_source_health_check_cmd(self) -> tuple[list[str], Path]:
        source_idx = self._selected_device_index(self.phone_source_probe_combo)
        anti_idx = self._selected_device_index(self.anc_output_combo)
        if source_idx is None:
            raise RuntimeError("quick health check needs a source output device selected")
        if anti_idx is None:
            raise RuntimeError("quick health check needs an anti output device selected")
        if source_idx == anti_idx:
            raise RuntimeError("quick health check needs source and anti outputs to be different")
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        cmd = build_phone_source_health_diagnostic_cmd(
            source_output_device=source_idx,
            anti_output_device=anti_idx,
            server_url=server_url,
            health_frequency_hz=float(self.phone_source_probe_frequency.get()),
            source_amplitude=float(self.phone_source_probe_amplitude.get()),
            anti_amplitude=max(0.0, float(self.phone_source_probe_amplitude.get()) * 0.3),
        )
        return cmd, PHONE_SOURCE_AUTHORITY_RUN_DIR

    def _set_phone_source_health_device_defaults(self) -> None:
        source_index = self._find_device_index_by_hint("jbl", "flip")
        anti_index = self._find_device_index_by_hint("macbook", "pro speakers")
        if source_index >= 0 and hasattr(self, "phone_source_probe_combo"):
            self._set_combobox_by_index(self.phone_source_probe_combo, source_index)
        if anti_index >= 0 and hasattr(self, "anc_output_combo"):
            self._set_combobox_by_index(self.anc_output_combo, anti_index)

    def _phone_source_raw_capture_config(self) -> dict[str, object]:
        capture_id = f"gui_{time.strftime('%Y%m%d-%H%M%S')}"
        frequency_hz = float(self.phone_source_probe_frequency.get())
        raw_capture_sec = max(0.5, float(self.phone_source_probe_raw_capture_sec.get()))
        return {
            "enabled": True,
            "capture_id": capture_id,
            "label": f"gui_source_{int(round(frequency_hz))}hz",
            "sample_rate": int(self.phone_source_probe_sample_rate.get()),
            "target_duration_sec": raw_capture_sec,
        }

    def _latest_phone_source_raw_capture_path(self) -> Path | None:
        try:
            status = self._fetch_phone_heartbeat()
        except Exception:
            return None
        mic = status.get("mic_meter", {}) if isinstance(status, dict) else {}
        if not isinstance(mic, dict):
            return None
        raw_capture = mic.get("raw_audio_capture", {})
        if not isinstance(raw_capture, dict):
            return None
        wav_path = str(raw_capture.get("wav_path") or "").strip()
        path = Path(wav_path) if wav_path else None
        if path is not None and path.exists():
            return path
        return None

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
        if self.anc_mode.get() == "phone_reference":
            phone_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
            self.anc_frequency.set(float(self.phone_lab_frequency.get()))
            cmd.extend(["--phone-server-url", phone_url])
            cmd.extend(["--phone-reference-timeout-sec", "300"])
            cmd.extend(["--phone-reference-poll-sec", "0.25"])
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

    def _manual_tone_cmd(self, *, output_device: int, amplitude: float, phase_deg: float) -> list[str]:
        return [
            sys.executable,
            str(TONE_PLAYER),
            "--output-device",
            str(int(output_device)),
            "--frequency-hz",
            str(float(self.manual_frequency.get())),
            "--amplitude",
            str(float(amplitude)),
            "--phase-deg",
            str(float(phase_deg)),
            "--sample-rate",
            str(int(self.manual_sample_rate.get())),
            "--block-size",
            str(int(self.manual_block_size.get())),
            "--duration",
            "3600",
        ]

    def start_manual_source_tone(self) -> None:
        source_idx = self._selected_device_index(self.manual_source_combo)
        if source_idx is None:
            self._log("Manual source tone needs a source output device selected.")
            return
        self._start_process(
            "manual_source_tone",
            self._manual_tone_cmd(
                output_device=source_idx,
                amplitude=float(self.manual_source_amplitude.get()),
                phase_deg=float(self.manual_source_phase.get()),
            ),
            "manual source tone",
        )
        self.manual_status.set("Manual source tone running.")

    def start_manual_anti_tone(self) -> None:
        anti_idx = self._selected_device_index(self.manual_anti_combo)
        if anti_idx is None:
            self._log("Manual anti-noise needs a Mac/anti output device selected.")
            return
        self._start_process(
            "manual_anti_tone",
            self._manual_tone_cmd(
                output_device=anti_idx,
                amplitude=float(self.manual_anti_amplitude.get()),
                phase_deg=float(self.manual_anti_phase.get()),
            ),
            "manual anti-noise tone",
        )
        self.manual_status.set("Manual anti-noise tone running.")

    def start_manual_cancellation_session(self) -> None:
        self._manual_session_dir = MANUAL_CANCELLATION_RUN_DIR / time.strftime("%Y%m%d-%H%M%S")
        self._manual_session_dir.mkdir(parents=True, exist_ok=True)
        self.start_phone_source_live_monitor()
        self.start_manual_source_tone()
        self.start_manual_anti_tone()
        self.manual_status.set(f"Manual cancellation session running. Artifacts: {self._manual_session_dir}")
        self._log(f"Manual cancellation session started: {self._manual_session_dir}")

    def stop_manual_cancellation_session(self) -> None:
        self._stop_process("manual_source_tone")
        self._stop_process("manual_anti_tone")
        self.stop_phone_source_live_monitor()
        self.manual_status.set("Manual cancellation session stopped.")
        if messagebox.askyesno(
            "Store manual session?",
            "Store the raw audio detected at the phone and the generated GUI logs for this session?",
        ):
            self._save_manual_session_artifacts()

    def _save_manual_session_artifacts(self) -> None:
        run_dir = self._manual_session_dir or (MANUAL_CANCELLATION_RUN_DIR / time.strftime("%Y%m%d-%H%M%S"))
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "gui_log.txt"
        log_path.write_text(self.log_text.get("1.0", "end"), encoding="utf-8")
        config = {
            "frequency_hz": float(self.manual_frequency.get()),
            "source_amplitude": float(self.manual_source_amplitude.get()),
            "source_phase_deg": float(self.manual_source_phase.get()),
            "anti_amplitude": float(self.manual_anti_amplitude.get()),
            "anti_phase_deg": float(self.manual_anti_phase.get()),
            "source_output_device": self._selected_device_index(self.manual_source_combo),
            "anti_output_device": self._selected_device_index(self.manual_anti_combo),
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        (run_dir / "manual_session.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
        self._log(f"Stored manual session logs/config in {run_dir}")
        self.record_manual_phone_audio()
        self.refresh_experiments()

    def record_manual_phone_audio(self) -> None:
        old_sec = float(self.phone_source_probe_raw_capture_sec.get())
        old_freq = float(self.phone_source_probe_frequency.get())
        self.phone_source_probe_raw_capture_sec.set(float(self.manual_capture_sec.get()))
        self.phone_source_probe_frequency.set(float(self.manual_frequency.get()))
        try:
            self.record_phone_source_audio()
        finally:
            self.phone_source_probe_raw_capture_sec.set(old_sec)
            self.phone_source_probe_frequency.set(old_freq)

    def _schedule_manual_tone_restart(self) -> None:
        if self._manual_restart_after_id is not None:
            self.after_cancel(self._manual_restart_after_id)
        self._manual_restart_after_id = self.after(350, self._restart_running_manual_tones)

    def _restart_running_manual_tones(self) -> None:
        self._manual_restart_after_id = None
        source_running = self._processes.get("manual_source_tone") is not None and self._processes["manual_source_tone"].process.poll() is None
        anti_running = self._processes.get("manual_anti_tone") is not None and self._processes["manual_anti_tone"].process.poll() is None
        if source_running:
            self._stop_process("manual_source_tone")
            self.start_manual_source_tone()
        if anti_running:
            self._stop_process("manual_anti_tone")
            self.start_manual_anti_tone()
        if source_running or anti_running:
            self.manual_status.set("Manual tones restarted with the latest tweak values.")

    def refresh_experiments(self) -> None:
        if not hasattr(self, "experiment_list"):
            return
        self._experiment_paths: list[Path] = []
        candidates: list[Path] = []
        if EXPERIMENT_NOTES_DIR.exists():
            candidates.extend(sorted(EXPERIMENT_NOTES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True))
        runs_dir = ROOT / "runs"
        if runs_dir.exists():
            candidates.extend(sorted([p for p in runs_dir.glob("*/*") if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)[:200])
        self.experiment_list.delete(0, "end")
        for path in candidates:
            self._experiment_paths.append(path)
            self.experiment_list.insert("end", str(path.relative_to(ROOT)))
        self.experiment_status.set(f"Loaded {len(candidates)} experiment notes/run directories.")

    def _load_selected_experiment(self) -> None:
        selection = self.experiment_list.curselection()
        if not selection:
            return
        path = self._experiment_paths[int(selection[0])]
        artifacts = [path] if path.is_file() else sorted([p for p in path.rglob("*") if p.is_file()])
        self._experiment_artifact_paths = artifacts
        self.artifact_list.delete(0, "end")
        for artifact in artifacts:
            label = str(artifact.relative_to(path.parent if path.is_file() else path))
            self.artifact_list.insert("end", label)
        self.experiment_status.set(f"{path.relative_to(ROOT)} has {len(artifacts)} artifacts.")
        if artifacts:
            self.artifact_list.selection_set(0)
            self._preview_selected_artifact()

    def _selected_artifact_path(self) -> Path | None:
        selection = self.artifact_list.curselection()
        if not selection:
            return None
        idx = int(selection[0])
        if idx < 0 or idx >= len(self._experiment_artifact_paths):
            return None
        return self._experiment_artifact_paths[idx]

    def _preview_selected_artifact(self) -> None:
        path = self._selected_artifact_path()
        if path is None:
            return
        self.experiment_viewer.configure(state="normal")
        self.experiment_viewer.delete("1.0", "end")
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt", ".log", ".json", ".csv"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            self.experiment_viewer.insert("end", text[:60000])
        elif suffix in {".wav", ".mp3", ".flac", ".aiff", ".aif", ".m4a"}:
            self.experiment_viewer.insert("end", f"Audio artifact: {path}\nUse Play selected audio to listen.")
        else:
            self.experiment_viewer.insert("end", f"Artifact: {path}\nUse Open selected to inspect it with the system viewer.")
        self.experiment_viewer.configure(state="disabled")
        self.experiment_status.set(str(path.relative_to(ROOT)))

    def play_selected_artifact(self) -> None:
        path = self._selected_artifact_path()
        if path is None:
            return
        if path.suffix.lower() not in {".wav", ".mp3", ".flac", ".aiff", ".aif", ".m4a"}:
            self.experiment_status.set("Selected artifact is not an audio file.")
            return
        threading.Thread(target=self._play_capture_file, args=(path,), daemon=True).start()

    def open_selected_artifact(self) -> None:
        path = self._selected_artifact_path()
        if path is None:
            return
        try:
            subprocess.run(["open", str(path)], check=False)
        except Exception as exc:
            self._log(f"Could not open artifact {path}: {exc}")

    def start_noise(self) -> None:
        self._start_process("noise", self._base_generator_cmd(), "noise")

    def stop_noise(self) -> None:
        self._stop_process("noise")

    def start_anc(self) -> None:
        if self.anc_mode.get() == "phone_reference" and not self._prepare_phone_demo():
            self._log("Not starting ANC because the phone prep did not complete.")
            return
        self._start_process("anc", self._base_anc_cmd(), "anc")

    def stop_anc(self) -> None:
        self._stop_process("anc")

    def start_both(self) -> None:
        self.start_noise()
        self.start_anc()

    def run_phone_source_probe(self) -> None:
        handle = self._processes.get("phone_source_probe")
        if handle is not None and handle.process.poll() is None:
            self._log("speaker source probe already running.")
            return
        try:
            cmd, run_dir = self._phone_source_probe_cmd()
        except Exception as exc:
            self._log(f"Cannot start speaker source probe: {exc}")
            self.phone_source_probe_status.set(f"Speaker source probe not started: {exc}")
            return
        self.phone_source_probe_status.set(f"Running speaker source probe. Artifacts will go to {run_dir}.")
        self._start_process(
            "phone_source_probe",
            cmd,
            "speaker source probe",
            log_path=run_dir / "speaker_source_probe.log",
        )

    def run_phone_source_health_check(self) -> None:
        handle = self._processes.get("phone_source_health_check")
        if handle is not None and handle.process.poll() is None:
            self._log("quick source health check already running.")
            return
        if not self._prepare_phone_demo():
            self.phone_source_probe_health_status.set("Quick health check not started: phone prep did not complete.")
            self._log("Quick health check not started because phone prep did not complete.")
            return
        try:
            self._set_phone_source_health_device_defaults()
            cmd, run_dir = self._phone_source_health_check_cmd()
        except Exception as exc:
            self._log(f"Cannot start quick source health check: {exc}")
            self.phone_source_probe_health_status.set(f"Quick health check not started: {exc}")
            return
        self.phone_source_probe_health_status.set(f"Running quick source health check. Artifacts will go to {run_dir}.")
        self._start_process(
            "phone_source_health_check",
            cmd,
            "quick source health check",
            cwd=ROOT,
            log_path=run_dir / "quick_source_health_check.log",
        )

    def start_phone_source_live_monitor(self) -> None:
        if bool(self.phone_source_probe_live_monitor.get()):
            self._log("Phone mic live monitor already running.")
            return
        self.phone_source_probe_live_monitor.set(True)
        self.after(0, self._poll_phone_source_live_monitor)
        self._log("Phone mic live monitor started.")
        self.phone_source_probe_monitor_status.set("Phone mic live monitor is running.")
        self.phone_live_monitor_state.set("Running.")

    def stop_phone_source_live_monitor(self) -> None:
        self.phone_source_probe_live_monitor.set(False)
        self.phone_source_probe_monitor_status.set("Phone mic monitor stopped.")
        self._log("Phone mic live monitor stopped.")
        self.phone_live_monitor_state.set("Stopped.")
        self.manual_db_status.set("Phone dBFS: monitor stopped.")

    def _schedule_phone_source_live_monitor(self) -> None:
        if not bool(self.phone_source_probe_live_monitor.get()):
            return
        self.after(max(100, int(float(self.phone_source_probe_monitor_poll.get()) * 1000)), self._poll_phone_source_live_monitor)

    def _poll_phone_source_live_monitor(self) -> None:
        if not bool(self.phone_source_probe_live_monitor.get()):
            return
        try:
            status = self._fetch_phone_heartbeat()
            summary = format_phone_live_monitor_summary(status)
            self.phone_live_monitor_state.set("Running.")
            self.phone_live_monitor_heartbeat.set(summary["heartbeat"])
            self.phone_live_monitor_meter.set(summary["meter"])
            self.phone_live_monitor_tone.set(summary["tone"])
            self.phone_live_monitor_capture.set(summary["capture"])
            self.phone_source_probe_monitor_status.set("Phone mic live monitor is running.")
            self.manual_db_status.set(summary["meter"])
        except Exception as exc:
            self.phone_source_probe_monitor_status.set(f"Phone mic monitor error: {exc}")
            self._log(f"Phone mic monitor error: {exc}")
            self.phone_live_monitor_state.set("Error.")
            self.phone_live_monitor_capture.set("none")
            self.manual_db_status.set(f"Phone dBFS unavailable: {exc}")
        finally:
            self._schedule_phone_source_live_monitor()

    def record_phone_source_audio(self) -> None:
        threading.Thread(target=self._record_phone_source_audio, daemon=True).start()

    def _record_phone_source_audio(self) -> None:
        if not self._prepare_phone_demo():
            self._log("Not recording phone audio because the phone prep did not complete.")
            return
        raw_capture = self._phone_source_raw_capture_config()
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        self.phone_source_probe_capture_status.set(
            f"Arming raw capture {raw_capture['capture_id']} for {raw_capture['target_duration_sec']:.1f}s."
        )
        try:
            post_phone_command(server_url, build_mic_meter_command(True, raw_capture=raw_capture, target_tone_frequency_hz=float(self.phone_source_probe_frequency.get())))
            deadline = time.time() + max(10.0, float(raw_capture["target_duration_sec"]) + 15.0)
            last_status: dict[str, object] = {}
            while time.time() < deadline:
                last_status = self._fetch_phone_heartbeat()
                mic = last_status.get("mic_meter", {}) if isinstance(last_status, dict) else {}
                raw_status = mic.get("raw_audio_capture", {}) if isinstance(mic, dict) else {}
                if isinstance(raw_status, dict) and str(raw_status.get("capture_id") or "") == str(raw_capture["capture_id"]):
                    state = "uploading" if raw_status.get("uploading") else "uploaded" if raw_status.get("uploaded") else "armed"
                    wav_path = str(raw_status.get("wav_path") or "").strip()
                    if wav_path:
                        self.phone_source_probe_capture_status.set(
                            f"Phone audio {state}: {Path(wav_path).name}"
                        )
                    else:
                        self.phone_source_probe_capture_status.set(
                            f"Phone audio {state}: {raw_capture['capture_id']}"
                        )
                    if raw_status.get("uploaded") or raw_status.get("error"):
                        break
                time.sleep(max(0.1, float(self.phone_source_probe_monitor_poll.get())))
            else:
                self.phone_source_probe_capture_status.set("Phone raw capture timed out.")
                self._log("Phone raw capture timed out.")
                return
            final_path = self._latest_phone_source_raw_capture_path()
            if final_path is not None:
                self.phone_source_probe_capture_status.set(f"Captured phone audio: {final_path.name}")
                self._log(f"Phone raw capture saved to {final_path}")
            else:
                self.phone_source_probe_capture_status.set("Phone raw capture finished, but no WAV path was reported.")
        except Exception as exc:
            self.phone_source_probe_capture_status.set(f"Phone raw capture failed: {exc}")
            self._log(f"Phone raw capture failed: {exc}")

    def play_last_phone_source_capture(self) -> None:
        path = self._latest_phone_source_raw_capture_path()
        if path is None:
            self._log("No phone raw capture WAV is available yet.")
            self.phone_source_probe_capture_status.set("No phone raw capture WAV is available yet.")
            return
        afplay = shutil.which("afplay")
        if afplay is None:
            self._log(f"afplay not found. Latest phone raw capture is {path}")
            self.phone_source_probe_capture_status.set(f"Latest phone raw capture: {path}")
            return
        threading.Thread(target=self._play_capture_file, args=(path,), daemon=True).start()

    def _play_capture_file(self, path: Path) -> None:
        try:
            subprocess.run([shutil.which("afplay") or "afplay", str(path)], cwd=str(ROOT), check=False)
            self._log(f"Played phone raw capture: {path}")
        except Exception as exc:
            self._log(f"Could not play phone raw capture {path}: {exc}")

    def stop_all(self) -> None:
        self.stop_noise()
        self.stop_anc()
        self.stop_phone_source_probe()
        self.stop_phone_source_live_monitor()
        self.stop_quiet_spot_demo()
        self._stop_process("manual_source_tone")
        self._stop_process("manual_anti_tone")
        self.stop_phone_tone()
        self.stop_phone_server()

    def clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _start_process(
        self,
        key: str,
        cmd: list[str],
        label: str,
        *,
        cwd: Path = ROOT,
        log_path: Path | None = None,
    ) -> None:
        if key in self._processes and self._processes[key].process.poll() is None:
            self._log(f"{label} already running.")
            return
        noise_out = self._selected_device_index(self.device_combo)
        anc_out = self._selected_device_index(self.anc_output_combo)
        same_output = noise_out is not None and anc_out is not None and noise_out == anc_out
        if key == "anc" and same_output and "noise" in self._processes and self._processes["noise"].process.poll() is None:
            self._log("Warning: noise generator and ANC are pointed at the same output device.")
        self._log(f"Starting {label}: {' '.join(cmd)}")
        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=str(cwd),
        )
        self._processes[key] = ProcessHandle(name=label, process=process, log_prefix=label, log_path=log_path)
        self._process_meta[key] = {"cwd": str(cwd), "cmd": cmd, "log_path": str(log_path) if log_path else None}
        threading.Thread(target=self._drain_process, args=(key,), daemon=True).start()
        self._set_status()

    def _phone_server_control_url(self) -> str:
        return f"http://127.0.0.1:{int(self.phone_lab_port.get())}"

    def _phone_metro_control_url(self) -> str:
        return "http://127.0.0.1:8081/status"

    def _fetch_phone_heartbeat(self) -> dict[str, object]:
        with urllib.request.urlopen(f"{self._phone_server_control_url()}/api/phone-heartbeat", timeout=2.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        status = payload.get("status") if isinstance(payload, dict) else {}
        return status if isinstance(status, dict) else {}

    def _adb_binary(self) -> str | None:
        adb = shutil.which("adb")
        if adb:
            return adb
        candidates = [
            Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "adb",
            Path.home() / "Android" / "Sdk" / "platform-tools" / "adb",
        ]
        for candidate in candidates:
            if candidate.exists():
                return str(candidate)
        return None

    def _ensure_adb_reverse(self, port: int = 8765) -> None:
        adb = self._adb_binary()
        if adb is None:
            self._log("adb not found; skipping adb reverse.")
            return
        try:
            result = subprocess.run(
                [adb, "reverse", f"tcp:{int(port)}", f"tcp:{int(port)}"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=10.0,
                check=True,
            )
            detail = (result.stdout or result.stderr or "ok").strip()
            self._log(f"Configured adb reverse tcp:{int(port)} tcp:{int(port)} ({detail})")
        except subprocess.CalledProcessError as exc:
            detail = (exc.stdout or exc.stderr or str(exc)).strip()
            self._log(f"adb reverse failed: {detail}")
        except Exception as exc:  # pragma: no cover - defensive startup path
            self._log(f"adb reverse failed: {exc}")

    def _phone_metro_cmd(self) -> list[str]:
        npm = shutil.which("npm")
        if npm is None:
            return []
        return [npm, "run", "start"]

    def _phone_metro_is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(self._phone_metro_control_url(), timeout=1.5) as response:
                body = response.read().decode("utf-8").strip()
                return response.status == 200 and "packager-status:running" in body
        except Exception:
            return False

    def _start_phone_metro(self) -> None:
        if self._phone_metro_is_healthy():
            self._log("Phone Metro already running; reusing it.")
            return
        cmd = self._phone_metro_cmd()
        if not cmd:
            self._log("npm not found; cannot start the phone Metro server.")
            return
        self._start_process("phone_metro", cmd, "phone metro", cwd=PHONE_APP_DIR)

    def _wait_for_phone_metro(self, timeout_sec: float = 30.0) -> bool:
        deadline = time.time() + float(timeout_sec)
        while time.time() < deadline:
            if self._phone_metro_is_healthy():
                return True
            handle = self._processes.get("phone_metro")
            if handle is not None and handle.process.poll() is not None:
                self._log(f"Phone Metro exited before becoming ready with code {handle.process.returncode}.")
                return False
            time.sleep(0.25)
        return False

    def _launch_phone_app(self) -> None:
        adb = self._adb_binary()
        if adb is None:
            self._log("adb not found; cannot launch the phone app screen.")
            return
        try:
            result = subprocess.run(
                build_phone_app_launch_cmd(adb),
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=10.0,
                check=True,
            )
            detail = (result.stdout or result.stderr or "ok").strip()
            self._log(f"Launched phone app screen via adb ({detail})")
        except subprocess.CalledProcessError as exc:
            detail = (exc.stdout or exc.stderr or str(exc)).strip()
            self._log(f"Failed to launch phone app screen: {detail}")
        except Exception as exc:  # pragma: no cover - defensive startup path
            self._log(f"Failed to launch phone app screen: {exc}")

    def _phone_server_is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self._phone_server_control_url()}/api/health", timeout=1.5) as response:
                return response.status == 200
        except Exception:
            return False

    def _wait_for_phone_server(self, timeout_sec: float = 10.0) -> bool:
        deadline = time.time() + float(timeout_sec)
        while time.time() < deadline:
            if self._phone_server_is_healthy():
                return True
            handle = self._processes.get("phone_server")
            if handle is not None and handle.process.poll() is not None:
                self._log(f"Phone server exited before becoming ready with code {handle.process.returncode}.")
                return False
            time.sleep(0.2)
        return False

    def _wait_for_phone_server_to_stop(self, timeout_sec: float = 3.0) -> bool:
        deadline = time.time() + float(timeout_sec)
        while time.time() < deadline:
            if not self._phone_server_is_healthy():
                return True
            time.sleep(0.2)
        return False

    def _phone_server_supports_heartbeat(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self._phone_server_control_url()}/api/phone-heartbeat", timeout=1.5) as response:
                return response.status == 200
        except Exception:
            return False

    def _stop_stale_phone_server_if_owned_by_repo(self) -> bool:
        lsof = shutil.which("lsof")
        if lsof is None:
            self._log("Existing phone server is incompatible, but lsof is unavailable to identify it.")
            return False
        try:
            result = subprocess.run(
                [lsof, f"-tiTCP:{int(self.phone_lab_port.get())}", "-sTCP:LISTEN"],
                capture_output=True,
                text=True,
                timeout=5.0,
                check=False,
            )
            pids = [pid.strip() for pid in result.stdout.splitlines() if pid.strip()]
            for pid in pids:
                ps = subprocess.run(
                    ["ps", "-p", pid, "-o", "command="],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                    check=False,
                )
                command = ps.stdout.strip()
                if "phone_noise_lab_server.py" not in command:
                    self._log(f"Port {int(self.phone_lab_port.get())} is held by a non-phone-lab process: {command}")
                    continue
                subprocess.run(["kill", pid], capture_output=True, text=True, timeout=5.0, check=False)
                self._log(f"Stopped stale phone server process {pid}.")
                time.sleep(0.5)
                return True
        except Exception as exc:  # pragma: no cover - defensive local process cleanup
            self._log(f"Could not inspect stale phone server process: {exc}")
        return False

    def _phone_server_cmd(self) -> list[str]:
        run_dir = ROOT / "runs" / "phone_noise_lab_gui" / time.strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        public_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(public_url)
        return [
            sys.executable,
            str(ROOT / "scripts" / "phone_noise_lab_server.py"),
            "--run-dir",
            str(run_dir),
            "--host",
            "0.0.0.0",
            "--port",
            str(int(self.phone_lab_port.get())),
            "--public-base-url",
            public_url,
        ]

    def start_phone_server(self) -> bool:
        self._ensure_adb_reverse(int(self.phone_lab_port.get()))
        if self._phone_server_is_healthy():
            if self._phone_server_supports_heartbeat():
                self._log(f"Phone server already running on {self._phone_server_control_url()}; reusing it.")
                return True
            self._log("Existing phone server is missing /api/phone-heartbeat; treating it as stale.")
            if self._stop_stale_phone_server_if_owned_by_repo() and not self._wait_for_phone_server_to_stop():
                self._log("Stale phone server is still listening; not starting a duplicate.")
                return False
        self._start_process("phone_server", self._phone_server_cmd(), "phone server")
        if self._wait_for_phone_server():
            self._log(f"Phone server is ready on {self._phone_server_control_url()}.")
            return True
        self._log("Phone server did not become ready; phone controls will stay blocked.")
        return False

    def stop_phone_server(self) -> None:
        self._stop_process("phone_server")

    def _post_phone_command(self, payload: dict[str, object]) -> dict[str, object]:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self._phone_server_control_url()}/api/command",
            data=data,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10.0) as response:
            raw = response.read().decode("utf-8")
        return json.loads(raw)

    def _phone_testbed_prep_cmd(self) -> list[str]:
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "prepare_phone_testbed.py"),
            "--server-url",
            server_url,
            "--public-base-url",
            server_url,
            "--server-port",
            str(int(self.phone_lab_port.get())),
            "--adb-reverse-port",
            str(int(self.phone_lab_port.get())),
            "--metro-port",
            "8081",
            "--mac-output-volume",
            str(int(self.phone_source_probe_mac_volume.get())),
            "--run-dir",
            str(ROOT / "runs" / "phone_testbed_gui"),
        ]
        return cmd

    def _phone_media_volume_cmd(self) -> list[str]:
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        return build_phone_media_volume_cmd(
            server_url=server_url,
            steps_from_min=int(self.phone_media_volume_steps_from_min.get()),
        )

    def play_phone_tone(self) -> None:
        self._ensure_adb_reverse(int(self.phone_lab_port.get()))
        if not self._prepare_phone_demo():
            self._log("Not sending play_tone because the phone prep did not complete.")
            return
        frequency = float(self.phone_lab_frequency.get())
        amplitude = float(self.phone_lab_amplitude.get())
        duration = float(self.phone_lab_duration.get())
        sample_rate = int(self.phone_lab_sample_rate.get())
        input_device = self._selected_device_index(self.anc_input_combo)
        threading.Thread(
            target=self._play_phone_tone_and_measure,
            args=(frequency, amplitude, duration, sample_rate, input_device),
            daemon=True,
        ).start()

    def _play_phone_tone_and_measure(
        self,
        frequency: float,
        amplitude: float,
        duration: float,
        sample_rate: int,
        input_device: int | None,
    ) -> None:
        pre_sec = 0.75
        post_sec = 0.25
        total_sec = pre_sec + max(0.25, float(duration)) + post_sec
        recording = None
        try:
            if input_device is not None:
                self._log(
                    "Measuring this phone tone with Mac input "
                    f"{input_device} for {total_sec:.1f}s; dB logs will appear after the tone."
                )
                recording = sd.rec(
                    int(round(total_sec * float(sample_rate))),
                    samplerate=int(sample_rate),
                    channels=1,
                    dtype="float32",
                    device=input_device,
                )
                time.sleep(pre_sec)
            else:
                self._log("No Mac input device selected; sending phone tone without loudness measurement.")
            response = self._post_phone_command(
                {
                    "kind": "play_tone",
                    "frequency_hz": frequency,
                    "amplitude": amplitude,
                    "duration_sec": duration,
                    "sample_rate": sample_rate,
                }
            )
            command = response.get("command", {})
            self._log(
                "Phone tone started: "
                f"{command.get('frequency_hz', frequency)} Hz @ "
                f"{command.get('amplitude', amplitude)}"
            )
            if recording is not None:
                sd.wait()
                stats = summarize_phone_noise_windows(
                    recording,
                    sample_rate=sample_rate,
                    frequency_hz=float(command.get("frequency_hz", frequency)),
                    pre_samples=int(round(pre_sec * float(sample_rate))),
                    tone_samples=int(round(float(command.get("duration_sec", duration)) * float(sample_rate))),
                    post_samples=int(round(post_sec * float(sample_rate))),
                )
                for line in format_phone_tone_measurement_lines(stats, float(command.get("frequency_hz", frequency))):
                    self._log(line)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            self._log(f"Failed to start phone tone: {exc}")
        except Exception as exc:  # pragma: no cover - defensive hardware path
            self._log(f"Failed to measure phone tone: {exc}")

    def stop_phone_tone(self) -> None:
        try:
            response = self._post_phone_command({"kind": "stop"})
            command = response.get("command", {})
            self._log(f"Phone tone stopped: {command.get('kind', 'stop')}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            self._log(f"Failed to stop phone tone: {exc}")

    def run_phone_media_volume_calibration(self) -> None:
        threading.Thread(target=self._run_phone_media_volume_calibration, daemon=True).start()

    def _run_phone_media_volume_calibration(self) -> None:
        if not self._prepare_phone_demo():
            self._log("Not running media volume calibration because the phone prep did not complete.")
            return
        cmd = self._phone_media_volume_cmd()
        self._log(f"Running phone media volume calibration: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=120.0,
                check=False,
            )
        except subprocess.TimeoutExpired:
            self._log("Phone media volume calibration timed out.")
            return
        output = (result.stdout or "") + (result.stderr or "")
        for line in output.splitlines():
            if line.strip():
                self._log(f"[phone media volume] {line}")
        if result.returncode != 0:
            self._log(f"Phone media volume calibration exited with code {result.returncode}.")
            return
        try:
            report = json.loads(result.stdout or "{}")
        except json.JSONDecodeError:
            self._log("Phone media volume calibration finished, but the helper did not return JSON.")
            return
        final_volume = report.get("final_volume")
        target_volume = report.get("target_volume")
        self._log(
            f"Phone media volume set to {final_volume} steps from min (target {target_volume})."
        )

    def route_mac_output_to_jbl(self) -> None:
        threading.Thread(target=self._route_mac_output_to_jbl, daemon=True).start()

    def route_mac_output_to_macbook(self) -> None:
        threading.Thread(target=self._route_mac_output_to_macbook, daemon=True).start()

    def _route_mac_output_to_jbl(self) -> None:
        self._set_macos_output_device("JBL Flip 5")

    def _route_mac_output_to_macbook(self) -> None:
        self._set_macos_output_device("MacBook Pro Speakers")

    def _prepare_phone_demo(self) -> bool:
        if self._wait_for_phone_preflight(timeout_sec=0.5):
            return True
        cmd = self._phone_testbed_prep_cmd()
        self._log(f"Running full phone testbed prep: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=240.0,
                check=False,
            )
        except subprocess.TimeoutExpired:
            self._log("Phone testbed prep timed out.")
            return False
        output = (result.stdout or "") + (result.stderr or "")
        for line in output.splitlines():
            if line.strip():
                self._log(f"[phone testbed prep] {line}")
        if result.returncode != 0:
            self._log(f"Phone testbed prep exited with code {result.returncode}.")
            return False
        ready = self._wait_for_phone_preflight(timeout_sec=5.0)
        if not ready:
            self._log("Phone testbed prep finished, but the phone preflight still is not ready.")
        return ready

    def _auto_start_phone_demo(self) -> None:
        if self.anc_mode.get() != "phone_reference":
            return
        if not self._prepare_phone_demo():
            return
        if self._wait_for_phone_preflight():
            self._log("Phone demo prepared. Use Play tone or Start ANC.")
        else:
            self._log("Phone demo is not ready. Check the phone screen and Metro log before Play tone or Start ANC.")

    def _quiet_spot_demo_cmd(self, candidate: dict[str, object] | None = None) -> tuple[list[str], Path]:
        source_idx = self._selected_device_index(self.quiet_spot_source_combo)
        anti_idx = self._selected_device_index(self.quiet_spot_anti_combo)
        if source_idx is None or anti_idx is None:
            raise RuntimeError("quiet-spot demo needs both source and anti output devices selected")
        server_url = self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765"
        self.phone_lab_public_url.set(server_url)
        run_dir = QUIET_SPOT_RUN_DIR
        if candidate is None:
            search_frequency = "auto"
            search_amplitudes = None
            search_phases = None
            search_mode = "adaptive"
            confirmation_candidates = "3"
            confirmation_repeats = "2"
        else:
            search_frequency = str(float(candidate.get("frequency_hz", self.quiet_spot_source_frequency.get())))
            search_amplitudes = str(float(candidate.get("amplitude", self.quiet_spot_source_amplitude.get())))
            search_phases = str(float(candidate.get("phase_deg", 0.0)))
            search_mode = "grid"
            confirmation_candidates = "1"
            confirmation_repeats = "2"
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "run_phone_quiet_spot_search.py"),
            "--source-output-device",
            str(source_idx),
            "--anti-output-device",
            str(anti_idx),
            "--server-url",
            server_url,
            "--source-frequency-hz",
            str(float(self.quiet_spot_source_frequency.get())),
            "--source-amplitude",
            str(float(self.quiet_spot_source_amplitude.get())),
            "--search-frequencies-hz",
            search_frequency,
            "--search-mode",
            search_mode,
            "--interleave-control",
            "--confirmation-candidates",
            confirmation_candidates,
            "--confirmation-repeats",
            confirmation_repeats,
            "--confirmation-score-sec",
            "2.0",
            "--final-hold-sec",
            "10",
            "--final-control-sec",
            "10",
            "--target-reduction-db",
            str(float(self.quiet_spot_target_reduction.get())),
            "--required-success-sec",
            str(float(self.quiet_spot_required_sec.get())),
            "--output-dir",
            str(run_dir),
        ]
        if search_amplitudes is not None:
            cmd.extend(["--search-amplitudes", search_amplitudes])
        if search_phases is not None:
            cmd.extend(["--search-phases-deg", search_phases])
        return cmd, run_dir

    def _quiet_spot_geometry_snapshot(self) -> dict[str, object]:
        return {
            "source_output_device": self._selected_device_index(self.quiet_spot_source_combo),
            "anti_output_device": self._selected_device_index(self.quiet_spot_anti_combo),
            "source_fixture_frequency_hz": float(self.quiet_spot_source_frequency.get()),
            "source_amplitude": float(self.quiet_spot_source_amplitude.get()),
            "target_reduction_db": float(self.quiet_spot_target_reduction.get()),
            "required_success_sec": float(self.quiet_spot_required_sec.get()),
        }

    def _quiet_spot_geometry_matches_report(self, report: dict[str, object]) -> bool:
        config = report.get("config", {})
        if not isinstance(config, dict):
            return False
        current = self._quiet_spot_geometry_snapshot()
        keys = [
            "source_output_device",
            "anti_output_device",
            "source_fixture_frequency_hz",
            "source_amplitude",
            "target_reduction_db",
            "required_success_sec",
        ]
        for key in keys:
            current_value = current.get(key)
            report_value = config.get(key)
            if current_value is None or report_value is None:
                return False
            if isinstance(current_value, float) or isinstance(report_value, float):
                if abs(float(current_value) - float(report_value)) > 1e-6:
                    return False
            elif current_value != report_value:
                return False
        return True

    def load_quiet_spot_preset(self) -> None:
        self.quiet_spot_source_frequency.set(140.0)
        self.quiet_spot_source_amplitude.set(0.16)
        self.quiet_spot_target_reduction.set(6.0)
        self.quiet_spot_required_sec.set(10.0)
        self.phone_lab_public_url.set(self.phone_lab_public_url.get().strip().rstrip("/") or "http://127.0.0.1:8765")
        self._set_quiet_spot_device_defaults()
        if self._selected_device_index(self.quiet_spot_source_combo) is None:
            self.quiet_spot_status.set(
                "Loaded the 140 Hz demo preset, but the JBL Flip 5 source is missing. Reconnect it to run the best-result demo."
            )
        else:
            self.quiet_spot_status.set("Loaded the 140 Hz demo preset. Run the quiet-spot demo when the phone path is ready.")

    def run_quiet_spot_demo(self) -> None:
        handle = self._processes.get("quiet_spot_demo")
        if handle is not None and handle.process.poll() is None:
            self._log("quiet spot demo already running.")
            return
        if not self._prepare_phone_demo():
            self.quiet_spot_status.set("Phone path is not ready yet; quiet-spot demo not started.")
            return
        try:
            cmd, run_dir = self._quiet_spot_demo_cmd()
        except Exception as exc:
            self._log(f"Cannot start quiet spot demo: {exc}")
            self.quiet_spot_status.set(f"Quiet-spot demo not started: {exc}")
            return
        self.quiet_spot_status.set(f"Running quiet-spot demo. Artifacts will go to {run_dir}.")
        self._start_process("quiet_spot_demo", cmd, "quiet spot demo")

    def replay_best_quiet_spot_candidate(self) -> None:
        handle = self._processes.get("quiet_spot_demo")
        if handle is not None and handle.process.poll() is None:
            self._log("quiet spot demo already running.")
            return
        report_path = self._latest_quiet_spot_report()
        if report_path is None:
            self._log("No prior quiet-spot report found; running the full demo instead.")
            self.run_quiet_spot_demo()
            return
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self._log(f"Could not read the prior quiet-spot report: {exc}")
            self.run_quiet_spot_demo()
            return
        candidate = None
        confirmed = report.get("confirmed_best_summary", {})
        if isinstance(confirmed, dict) and isinstance(confirmed.get("candidate"), dict):
            candidate = confirmed["candidate"]
        elif isinstance(report.get("best_score"), dict) and isinstance(report["best_score"].get("candidate"), dict):
            candidate = report["best_score"]["candidate"]
        if not isinstance(candidate, dict):
            self._log("Prior quiet-spot report did not include a candidate; running the full demo instead.")
            self.run_quiet_spot_demo()
            return
        if not self._quiet_spot_geometry_matches_report(report):
            self._log(
                "Prior quiet-spot report was recorded under a different geometry or source setting; "
                "running the full demo instead of replaying a stale candidate."
            )
            self.run_quiet_spot_demo()
            return
        if not self._prepare_phone_demo():
            self.quiet_spot_status.set("Phone path is not ready yet; quiet-spot replay not started.")
            return
        try:
            cmd, run_dir = self._quiet_spot_demo_cmd(candidate)
        except Exception as exc:
            self._log(f"Cannot replay quiet spot candidate: {exc}")
            self.quiet_spot_status.set(f"Quiet-spot replay not started: {exc}")
            return
        candidate_text = (
            f"{float(candidate.get('frequency_hz', 0.0)):.1f} Hz, "
            f"amp {float(candidate.get('amplitude', 0.0)):.3f}, "
            f"phase {float(candidate.get('phase_deg', 0.0)):.1f} deg"
        )
        self.quiet_spot_status.set(f"Replaying best candidate {candidate_text}. Artifacts will go to {run_dir}.")
        self._start_process("quiet_spot_demo", cmd, "quiet spot demo")

    def stop_quiet_spot_demo(self) -> None:
        self._stop_process("quiet_spot_demo")

    def stop_phone_source_probe(self) -> None:
        self._stop_process("phone_source_probe")

    def open_phone_source_probe_report_dir(self) -> None:
        PHONE_SOURCE_VISIBILITY_RUN_DIR.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run(["open", str(PHONE_SOURCE_VISIBILITY_RUN_DIR)], check=False)
            self._log(f"Opened speaker source probe report dir: {PHONE_SOURCE_VISIBILITY_RUN_DIR}")
        except Exception as exc:  # pragma: no cover - UI convenience only
            self._log(f"Could not open speaker source probe report dir: {exc}")

    def _latest_phone_source_probe_report(self) -> Path | None:
        latest_pointer = PHONE_SOURCE_VISIBILITY_RUN_DIR / "latest_report.json"
        if latest_pointer.exists():
            try:
                payload = json.loads(latest_pointer.read_text(encoding="utf-8"))
                report_path = Path(str(payload.get("report_path") or ""))
                if report_path.exists():
                    return report_path
            except Exception:
                pass
        if not PHONE_SOURCE_VISIBILITY_RUN_DIR.exists():
            return None
        reports = sorted(PHONE_SOURCE_VISIBILITY_RUN_DIR.glob("*/report.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return reports[0] if reports else None

    def _log_phone_source_probe_report_summary(self, report_path: Path | None = None) -> None:
        report_path = report_path or self._latest_phone_source_probe_report()
        if report_path is None or not report_path.exists():
            self._log("Speaker source probe finished, but no report.json was found.")
            return
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self._log(f"Speaker source probe report could not be read: {exc}")
            return
        lines = format_phone_source_visibility_report_lines(report)
        for line in lines:
            self._log(line)
        if lines:
            target = float(self.phone_source_probe_target_delta.get())
            observed = None
            results = report.get("results", [])
            first_result = results[0] if isinstance(results, list) and results and isinstance(results[0], dict) else {}
            if isinstance(first_result, dict) and isinstance(first_result.get("tone_delta_db"), (int, float)):
                observed = float(first_result.get("tone_delta_db"))
            if observed is not None:
                self.phone_source_probe_status.set(
                    f"{lines[0]} Target {target:.1f} dB, observed {observed:.1f} dB."
                )
            else:
                self.phone_source_probe_status.set(lines[0])

    def _latest_phone_source_health_report(self) -> Path | None:
        if not PHONE_SOURCE_AUTHORITY_RUN_DIR.exists():
            return None
        reports = sorted(PHONE_SOURCE_AUTHORITY_RUN_DIR.glob("*/report.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return reports[0] if reports else None

    def _log_phone_source_health_report_summary(self, report_path: Path | None = None) -> None:
        report_path = report_path or self._latest_phone_source_health_report()
        if report_path is None or not report_path.exists():
            self._log("Quick source health check finished, but no report.json was found.")
            return
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self._log(f"Quick source health report could not be read: {exc}")
            return
        self._log(f"Quick source health check report: {report_path}")
        self._log(
            "  source_delta_db="
            f"{report.get('source_delta_db')} anti_delta_db={report.get('anti_delta_db')} "
            f"source_visible={report.get('source_visible')} anti_visible={report.get('anti_visible')} "
            f"all_have_authority={report.get('all_have_authority')}"
        )
        target = float(self.phone_source_probe_target_delta.get())
        source_delta = report.get("source_delta_db")
        target_note = "unknown"
        if isinstance(source_delta, (int, float)):
            target_note = f"target={target:.1f} dB delta={float(source_delta):.1f} dB gap={float(source_delta) - target:.1f} dB"
        self.phone_source_probe_health_status.set(
            f"Quick health check complete: source_delta_db={report.get('source_delta_db')} anti_delta_db={report.get('anti_delta_db')} {target_note}"
        )

    def open_quiet_spot_report_dir(self) -> None:
        QUIET_SPOT_RUN_DIR.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run(["open", str(QUIET_SPOT_RUN_DIR)], check=False)
            self._log(f"Opened quiet spot report dir: {QUIET_SPOT_RUN_DIR}")
        except Exception as exc:  # pragma: no cover - UI convenience only
            self._log(f"Could not open quiet spot report dir: {exc}")

    def open_phone_source_capture_dir(self) -> None:
        try:
            capture_dir = self._latest_phone_source_raw_capture_path()
            if capture_dir is not None:
                subprocess.run(["open", str(capture_dir.parent)], check=False)
                self._log(f"Opened phone raw capture dir: {capture_dir.parent}")
                return
            subprocess.run(["open", str(PHONE_SOURCE_AUTHORITY_RUN_DIR)], check=False)
            self._log(f"Opened phone source health dir: {PHONE_SOURCE_AUTHORITY_RUN_DIR}")
        except Exception as exc:  # pragma: no cover - UI convenience only
            self._log(f"Could not open phone capture dir: {exc}")

    def _latest_quiet_spot_report(self) -> Path | None:
        if not QUIET_SPOT_RUN_DIR.exists():
            return None
        reports = sorted(QUIET_SPOT_RUN_DIR.glob("*/report.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return reports[0] if reports else None

    def _log_quiet_spot_report_summary(self, report_path: Path | None = None) -> None:
        report_path = report_path or self._latest_quiet_spot_report()
        if report_path is None or not report_path.exists():
            self._log("Quiet-spot demo finished, but no report.json was found.")
            return
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self._log(f"Quiet-spot report could not be read: {exc}")
            return
        final_score = report.get("final_score", {})
        confirmed = report.get("confirmed_best_summary", {})
        reduction = final_score.get("reduction_db")
        duration = final_score.get("duration_sec")
        gate = report.get("success_gate", {})
        candidate = confirmed.get("candidate") if isinstance(confirmed, dict) else None
        if isinstance(candidate, dict):
            candidate_text = (
                f"{float(candidate.get('frequency_hz', 0.0)):.1f} Hz, "
                f"amp {float(candidate.get('amplitude', 0.0)):.3f}, "
                f"phase {float(candidate.get('phase_deg', 0.0)):.1f} deg"
            )
        else:
            candidate_text = "unknown candidate"
        if isinstance(reduction, (int, float)) and isinstance(duration, (int, float)):
            self.quiet_spot_status.set(
                f"Last demo: {candidate_text}, reduction {float(reduction):.2f} dB for {float(duration):.1f}s, gate ok={bool(gate.get('ok'))}."
            )
        else:
            self.quiet_spot_status.set(f"Last demo complete. Report: {report_path}")
        self._log(f"Quiet-spot demo report: {report_path}")
        self._log(
            "Quiet-spot demo result: "
            f"candidate={candidate_text}, reduction_db={reduction}, duration_sec={duration}, gate={gate}"
        )

    def _phone_preflight_result(self):
        return run_phone_lab_preflight(
            server_url=self._phone_server_control_url(),
            adb_reverse_port=int(self.phone_lab_port.get()),
        )

    def _log_phone_preflight_result(self, result) -> None:
        payload = format_preflight_result(result)
        self._log(f"Phone preflight ok={payload['ok']}: {payload['checks']}")

    def _phone_preflight_is_ready(self) -> bool:
        try:
            result = self._phone_preflight_result()
            self._log_phone_preflight_result(result)
            return bool(result.ok)
        except Exception as exc:  # pragma: no cover - defensive startup path
            self._log(f"Phone preflight failed: {exc}")
            return False

    def _log_phone_preflight(self) -> None:
        self._phone_preflight_is_ready()

    def _wait_for_phone_preflight(self, timeout_sec: float = 20.0) -> bool:
        deadline = time.time() + float(timeout_sec)
        last_result = None
        last_error: Exception | None = None
        while time.time() < deadline:
            try:
                last_result = self._phone_preflight_result()
                last_error = None
                if last_result.ok:
                    self._log_phone_preflight_result(last_result)
                    return True
            except Exception as exc:  # pragma: no cover - defensive startup path
                last_error = exc
            time.sleep(0.5)
        if last_result is not None:
            self._log_phone_preflight_result(last_result)
        elif last_error is not None:
            self._log(f"Phone preflight failed: {last_error}")
        return False

    def _clear_phone_tone_state(self) -> None:
        try:
            response = self._post_phone_command({"kind": "stop"})
            command = response.get("command", {})
            self._log(f"Reset phone tone state: {command.get('kind', 'stop')}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            self._log(f"Could not reset phone tone state: {exc}")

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
        log_handle = open(handle.log_path, "a", encoding="utf-8") if handle.log_path is not None else None
        for line in handle.process.stdout:
            if log_handle is not None:
                log_handle.write(line)
                if not line.endswith("\n"):
                    log_handle.write("\n")
                log_handle.flush()
            self._log(f"[{handle.log_prefix}] {line.rstrip()}")
        handle.process.wait()
        if log_handle is not None:
            log_handle.close()
        self._log(f"{handle.name} exited with code {handle.process.returncode}.")
        if key == "phone_source_probe":
            self.after(0, self._log_phone_source_probe_report_summary)
        if key == "phone_source_health_check":
            self.after(0, self._log_phone_source_health_report_summary)
        if key == "quiet_spot_demo":
            self.after(0, self._log_quiet_spot_report_summary)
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
