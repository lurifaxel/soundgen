from __future__ import annotations

import json
import socket
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import urllib.request
from xml.sax.saxutils import escape

import numpy as np
from scipy.io import wavfile

try:
    from src.noise_canceller import analyze_band, rms_db
except ImportError:  # pragma: no cover - supports direct imports from ``src/`` scripts
    from noise_canceller import analyze_band, rms_db


@dataclass
class PhoneToneCommand:
    command_id: str
    kind: str
    frequency_hz: float
    amplitude: float
    duration_sec: float
    sample_rate: int
    audio_file: str
    audio_url: str
    created_utc: str


@dataclass
class PhoneNoiseLabMeasurementConfig:
    sample_rate: int = 48000
    input_device: int | None = None
    frequency_hz: float = 120.0
    tone_amplitude: float = 0.2
    pre_tone_sec: float = 1.5
    tone_sec: float = 6.0
    post_tone_sec: float = 0.75
    server_url: str = "http://127.0.0.1:8765"


def utc_timestamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def resolve_sounddevice_output_device_spec(device_spec: int | str, *, role: str) -> tuple[int, str]:
    """Resolve a sounddevice output device from an index or device name.

    The lookup prefers an exact case-insensitive name match, then a substring
    match, then a numeric index if the spec parses as one.
    """

    try:
        import sounddevice as sd
    except Exception as exc:  # pragma: no cover - environment/bootstrap failure
        raise RuntimeError(f"sounddevice is required to resolve {role} output device") from exc

    if isinstance(device_spec, int):
        device = sd.query_devices(int(device_spec))
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            raise RuntimeError(f"{role} output device {device_spec} does not provide output channels")
        return int(device_spec), str(device.get("name") or f"device {device_spec}")

    spec = str(device_spec).strip()
    if not spec:
        raise RuntimeError(f"{role} output device spec is empty")

    if spec.isdigit() or (spec.startswith("-") and spec[1:].isdigit()):
        index = int(spec)
        device = sd.query_devices(index)
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            raise RuntimeError(f"{role} output device {device_spec} does not provide output channels")
        return index, str(device.get("name") or f"device {index}")

    try:
        devices = sd.query_devices()
    except Exception as exc:  # pragma: no cover - environment/bootstrap failure
        raise RuntimeError(f"cannot list sound devices to resolve {role} output device {device_spec!r}") from exc

    spec_lower = spec.lower()
    fallback: tuple[int, str] | None = None
    for index, device in enumerate(devices):
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            continue
        name = str(device.get("name") or "")
        name_lower = name.lower()
        if fallback is None:
            fallback = (index, name)
        if name_lower == spec_lower:
            return index, name
    for index, device in enumerate(devices):
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            continue
        name = str(device.get("name") or "")
        if spec_lower in name.lower():
            return index, name
    if fallback is not None:
        raise RuntimeError(
            f"could not resolve {role} output device {device_spec!r}; available output devices were queried but no exact or substring match was found"
        )
    raise RuntimeError(f"could not resolve {role} output device {device_spec!r}; no output-capable devices were available")


def make_command_id(prefix: str = "cmd") -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    return f"{prefix}_{stamp}_{uuid.uuid4().hex[:8]}"


def guess_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return str(sock.getsockname()[0])
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def guess_public_base_url(port: int, host: str | None = None) -> str:
    ip = host if host and host not in {"0.0.0.0", "::"} else guess_local_ip()
    return f"http://{ip}:{int(port)}"


def generate_tone_wave(
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
    *,
    fade_sec: float = 0.01,
) -> np.ndarray:
    n = max(1, int(round(float(duration_sec) * float(sample_rate))))
    t = np.arange(n, dtype=np.float64) / float(sample_rate)
    wave = np.sin(2.0 * np.pi * float(frequency_hz) * t)
    fade_n = min(max(1, int(round(float(fade_sec) * float(sample_rate)))), max(1, n // 2))
    envelope = np.ones(n, dtype=np.float64)
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float64)
    envelope[:fade_n] = ramp
    envelope[-fade_n:] = ramp[::-1]
    wave *= envelope
    peak = float(np.max(np.abs(wave)))
    if peak > 1e-12:
        wave /= peak
    wave *= float(np.clip(amplitude, 0.0, 1.0))
    return wave.astype(np.float32)


def write_tone_asset(
    path: Path,
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
) -> Path:
    wave = generate_tone_wave(sample_rate, frequency_hz, amplitude, duration_sec)
    pcm16 = np.asarray(np.round(np.clip(wave, -1.0, 1.0) * 32767.0), dtype=np.int16)
    wavfile.write(path, int(sample_rate), pcm16)
    return path


def summarize_raw_audio_window(
    wav_path: Path | str,
    *,
    frequency_hz: float,
    duration_sec: float | None = None,
    start_sec: float | None = None,
) -> dict[str, object]:
    audio_path = Path(wav_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"raw audio capture does not exist: {audio_path}")

    sample_rate, samples = wavfile.read(audio_path)
    samples_array = np.asarray(samples, dtype=np.float64)
    if np.issubdtype(samples.dtype, np.integer):
        samples_array = samples_array / max(float(np.iinfo(samples.dtype).max), 1.0)
    if samples_array.ndim > 1:
        samples_array = np.mean(samples_array, axis=1)
    samples_array = samples_array.reshape(-1)
    if samples_array.size == 0:
        raise ValueError(f"raw audio capture is empty: {audio_path}")

    if duration_sec is None:
        if start_sec is None:
            start_index = 0
            end_index = samples_array.size
        else:
            start_index = int(round(max(0.0, float(start_sec)) * int(sample_rate)))
            if start_index >= samples_array.size:
                raise ValueError(
                    f"raw audio window start {start_sec} sec is beyond capture duration "
                    f"{samples_array.size / float(sample_rate):.3f} sec: {audio_path}"
                )
            end_index = samples_array.size
    else:
        window_samples = int(round(max(0.0, float(duration_sec)) * int(sample_rate)))
        window_samples = max(1, min(samples_array.size, window_samples))
        if start_sec is None:
            start_index = max(0, int(round((samples_array.size - window_samples) / 2.0)))
        else:
            start_index = int(round(max(0.0, float(start_sec)) * int(sample_rate)))
        if start_index >= samples_array.size:
            raise ValueError(
                f"raw audio window start {start_sec} sec is beyond capture duration "
                f"{samples_array.size / float(sample_rate):.3f} sec: {audio_path}"
            )
        end_index = min(samples_array.size, start_index + max(1, window_samples))
    window = samples_array[start_index:end_index]
    if window.size == 0:
        raise ValueError(f"raw audio window is empty: {audio_path}")

    centered = window - float(np.mean(window))
    window_fn = np.hanning(centered.size).astype(np.float64) if centered.size > 1 else np.ones(1, dtype=np.float64)
    normalizer = float(np.sum(window_fn)) if float(np.sum(window_fn)) > 1e-12 else float(centered.size)
    time_axis = np.arange(centered.size, dtype=np.float64) / float(sample_rate)
    reference = np.exp(-2.0j * np.pi * float(frequency_hz) * time_axis)
    tone_complex = np.sum(centered * window_fn * reference) / max(normalizer, 1e-12)
    tone_mag = float(np.abs(tone_complex))
    tone_mag_db = 20.0 * np.log10(max(tone_mag, 1e-12))
    tone_phase_deg = float(np.degrees(np.angle(tone_complex)))
    wideband_rms_db = rms_db(centered)
    window_duration_sec = float(window.size) / float(sample_rate)
    window_start_sec = float(start_index) / float(sample_rate)
    return {
        "sample_rate": int(sample_rate),
        "sample_count": int(window.size),
        "frequency_hz": float(frequency_hz),
        "tone_bin_hz": float(frequency_hz),
        "tone_mag_dbfs": float(tone_mag_db),
        "tone_complex_real": float(np.real(tone_complex)),
        "tone_complex_imag": float(np.imag(tone_complex)),
        "tone_complex_magnitude": float(tone_mag),
        "tone_complex_phase_deg": float(tone_phase_deg),
        "wideband_rms_dbfs": float(wideband_rms_db),
        "window_start_sec": float(window_start_sec),
        "window_duration_sec": float(window_duration_sec),
        "band_source": "raw_audio",
        "wav_path": str(audio_path),
        "error": None,
    }


def summarize_raw_audio_band(
    wav_path: Path | str,
    *,
    frequency_hz: float,
) -> dict[str, object]:
    return summarize_raw_audio_window(wav_path, frequency_hz=frequency_hz)


def build_phone_tone_command(
    run_dir: Path,
    *,
    base_url: str,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
    sample_rate: int,
    command_id: str | None = None,
) -> dict[str, object]:
    command_id = command_id or make_command_id("tone")
    audio_file = f"{command_id}.wav"
    audio_path = run_dir / audio_file
    write_tone_asset(audio_path, sample_rate, frequency_hz, amplitude, duration_sec)
    created_utc = utc_timestamp()
    payload = PhoneToneCommand(
        command_id=command_id,
        kind="play_tone",
        frequency_hz=float(frequency_hz),
        amplitude=float(amplitude),
        duration_sec=float(duration_sec),
        sample_rate=int(sample_rate),
        audio_file=audio_file,
        audio_url=f"{base_url}/artifacts/{audio_file}",
        created_utc=created_utc,
    )
    return asdict(payload)


def build_stop_command() -> dict[str, object]:
    return {
        "command_id": make_command_id("stop"),
        "kind": "stop",
        "created_utc": utc_timestamp(),
    }


def build_mic_meter_command(
    enabled: bool,
    *,
    mic_config: dict[str, object] | None = None,
    raw_capture: dict[str, object] | None = None,
    target_tone_frequency_hz: float | None = None,
    extra_tone_frequencies_hz: list[float] | None = None,
) -> dict[str, object]:
    kind = "enable_mic_meter" if enabled else "disable_mic_meter"
    return {
        "command_id": make_command_id("mic_meter"),
        "kind": kind,
        "enabled": bool(enabled),
        "mic_config": mic_config if isinstance(mic_config, dict) else None,
        "raw_capture": raw_capture if isinstance(raw_capture, dict) else None,
        "target_tone_frequency_hz": float(target_tone_frequency_hz) if isinstance(target_tone_frequency_hz, (int, float)) else None,
        "extra_tone_frequencies_hz": [float(value) for value in extra_tone_frequencies_hz or []],
        "created_utc": utc_timestamp(),
    }


def build_media_volume_command(
    steps_from_min: int,
    *,
    settle_ms: int = 100,
    command_id: str | None = None,
) -> dict[str, object]:
    return {
        "command_id": command_id or make_command_id("media_volume"),
        "kind": "set_media_volume_steps_from_min",
        "stream": "STREAM_MUSIC",
        "steps_from_min": int(steps_from_min),
        "settle_ms": int(settle_ms),
        "created_utc": utc_timestamp(),
    }


def post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{server_url.rstrip('/')}/api/command",
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout_sec) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_phone_heartbeat(server_url: str, timeout_sec: float = 1.0) -> dict[str, object]:
    with urllib.request.urlopen(f"{server_url.rstrip('/')}/api/phone-heartbeat", timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise RuntimeError(f"phone heartbeat was not ok: {payload}")
    status = payload.get("status")
    if not isinstance(status, dict):
        raise RuntimeError(f"unexpected phone heartbeat payload: {payload!r}")
    return status


def phone_mic_meter_is_ready(status: dict[str, object]) -> bool:
    mic_meter = status.get("mic_meter")
    return isinstance(mic_meter, dict) and bool(mic_meter.get("ok"))


def _phone_mic_meter_latest_activity_ms(mic_meter: dict[str, object]) -> float | None:
    candidates: list[float] = []

    def add(value: object) -> None:
        if isinstance(value, (int, float)):
            numeric = float(value)
            if numeric > 0:
                candidates.append(numeric)

    add(mic_meter.get("updated_at_ms"))
    stream_heartbeat = mic_meter.get("stream_heartbeat")
    if isinstance(stream_heartbeat, dict):
        add(stream_heartbeat.get("last_buffer_at_ms"))
    low_frequency = mic_meter.get("low_frequency_telemetry")
    if isinstance(low_frequency, dict):
        add(low_frequency.get("updated_at_ms"))
    target_tone = mic_meter.get("target_tone_telemetry")
    if isinstance(target_tone, dict):
        add(target_tone.get("updated_at_ms"))
    if not candidates:
        return None
    return max(candidates)


def phone_mic_meter_is_fresh(status: dict[str, object], *, max_age_sec: float = 5.0) -> bool:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not bool(mic_meter.get("ok")):
        return False
    freshness_ok = mic_meter.get("freshness_ok")
    if freshness_ok is True:
        return freshness_ok
    stream_heartbeat = mic_meter.get("stream_heartbeat")
    if isinstance(stream_heartbeat, dict):
        last_buffer_age_ms = stream_heartbeat.get("last_buffer_age_ms")
        if isinstance(last_buffer_age_ms, (int, float)) and float(last_buffer_age_ms) >= 0:
            return float(last_buffer_age_ms) <= float(max_age_sec) * 1000.0
    latest_activity_ms = _phone_mic_meter_latest_activity_ms(mic_meter)
    if latest_activity_ms is not None:
        age_ms = (time.time() * 1000.0) - latest_activity_ms
        return age_ms <= float(max_age_sec) * 1000.0
    if isinstance(freshness_ok, bool):
        return freshness_ok
    return False


def phone_app_is_ready(status: dict[str, object]) -> bool:
    return (
        str(status.get("screen") or "") == "phone-noise-source"
        and str(status.get("connection_state") or "") == "connected"
        and bool(status.get("audio_primed"))
        and phone_mic_meter_is_ready(status)
    )


def phone_heartbeat_is_fresh(status: dict[str, object], *, max_age_sec: float = 5.0) -> bool:
    updated_utc = str(status.get("updated_utc") or "").strip()
    if not updated_utc:
        return False
    try:
        if updated_utc.endswith("Z"):
            updated_utc = updated_utc[:-1] + "+00:00"
        updated_at = datetime.fromisoformat(updated_utc)
    except ValueError:
        return False
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - updated_at.astimezone(timezone.utc)
    return age.total_seconds() <= float(max_age_sec)


def wait_for_phone_mic_meter_ready(
    server_url: str,
    *,
    timeout_sec: float = 15.0,
    poll_sec: float = 0.25,
    require_fresh: bool = False,
    max_age_sec: float = 5.0,
) -> dict[str, object]:
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, object] | None = None
    while time.time() < deadline:
        status = fetch_phone_heartbeat(server_url, timeout_sec=min(2.0, poll_sec * 4.0))
        last_status = status
        if (
            phone_mic_meter_is_ready(status)
            and (
                not require_fresh
                or (phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec) and phone_mic_meter_is_fresh(status, max_age_sec=max_age_sec))
            )
        ):
            return status
        time.sleep(poll_sec)
    raise RuntimeError(f"phone mic meter did not become ready before timeout: {last_status}")


def wait_for_phone_app_ready(
    server_url: str,
    *,
    timeout_sec: float = 15.0,
    poll_sec: float = 0.25,
    require_fresh: bool = False,
    max_age_sec: float = 5.0,
) -> dict[str, object]:
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, object] | None = None
    while time.time() < deadline:
        status = fetch_phone_heartbeat(server_url, timeout_sec=min(2.0, poll_sec * 4.0))
        last_status = status
        if (
            phone_app_is_ready(status)
            and (
                not require_fresh
                or (phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec) and phone_mic_meter_is_fresh(status, max_age_sec=max_age_sec))
            )
        ):
            return status
        time.sleep(poll_sec)
    raise RuntimeError(f"phone app did not become ready before timeout: {last_status}")


def summarize_phone_noise_windows(
    mic: np.ndarray,
    *,
    sample_rate: int,
    frequency_hz: float,
    pre_samples: int,
    tone_samples: int,
    post_samples: int,
) -> dict[str, object]:
    mic = np.asarray(mic, dtype=np.float32).reshape(-1)
    pre_samples = max(1, min(int(pre_samples), mic.size))
    tone_start = pre_samples
    tone_end = min(mic.size, tone_start + max(1, int(tone_samples)))
    post_start = tone_end
    post_end = min(mic.size, post_start + max(1, int(post_samples)))

    before = mic[:pre_samples]
    during = mic[tone_start:tone_end]
    after = mic[post_start:post_end] if post_end > post_start else np.empty(0, dtype=np.float32)

    before_stats = analyze_band(before, sample_rate, frequency_hz)
    during_stats = analyze_band(during if during.size else before, sample_rate, frequency_hz)
    after_stats = analyze_band(after if after.size else during, sample_rate, frequency_hz)

    return {
        "before": before_stats,
        "during": during_stats,
        "after": after_stats,
        "before_rms_db": float(rms_db(before)),
        "during_rms_db": float(rms_db(during if during.size else before)),
        "after_rms_db": float(rms_db(after if after.size else during)),
        "tone_mag_delta_db": float(during_stats["tone_mag_db"] - before_stats["tone_mag_db"]),
        "wideband_delta_db": float(rms_db(during if during.size else before) - rms_db(before)),
    }


def _svg_rect(x: float, y: float, w: float, h: float, *, fill: str, stroke: str = "none") -> str:
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" />'


def _svg_text(x: float, y: float, text: str, *, size: int = 12, fill: str = "#20322f", anchor: str = "start") -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-family="Helvetica, Arial, sans-serif">{escape(text)}</text>'
    )


def _svg_polyline(points: list[tuple[float, float]], *, stroke: str, width: float = 2.0, fill: str = "none") -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polyline points="{coords}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" />'


def render_phone_noise_lab_summary_svg(report: dict, run_dir: Path) -> Path | None:
    phone = report.get("phone_command", {})
    summary = report.get("summary", {})
    mic_file = report.get("mic_recording_file")
    if not mic_file:
        return None
    mic_path = run_dir / str(mic_file)
    if not mic_path.exists():
        return None
    sample_rate = int(report.get("config", {}).get("sample_rate", 48000))
    read_sr, mic = wavfile.read(mic_path)
    if int(read_sr) != sample_rate:
        return None
    mic = np.asarray(mic, dtype=np.float32)
    if mic.ndim > 1:
        mic = mic[:, 0]

    pre_samples = int(report.get("timing", {}).get("pre_tone_samples", max(1, mic.size // 4)))
    tone_samples = int(report.get("timing", {}).get("tone_samples", max(1, mic.size // 2)))
    post_samples = int(report.get("timing", {}).get("post_tone_samples", max(1, mic.size - pre_samples - tone_samples)))
    stats = summarize_phone_noise_windows(
        mic,
        sample_rate=sample_rate,
        frequency_hz=float(phone.get("frequency_hz", 120.0)),
        pre_samples=pre_samples,
        tone_samples=tone_samples,
        post_samples=post_samples,
    )

    width = 1200.0
    height = 720.0
    header_h = 84.0
    margin = 36.0
    body_top = header_h + 18.0
    left_x = 36.0
    left_y = body_top
    left_w = 330.0
    left_h = height - left_y - margin
    chart_x = left_x + left_w + 18.0
    chart_y = body_top
    chart_w = width - chart_x - margin
    chart_h = height - chart_y - margin

    mic_view = mic[: min(mic.size, 640)]
    if mic_view.size < 2:
        mic_view = np.pad(mic_view, (0, 2 - mic_view.size))
    mic_points: list[tuple[float, float]] = []
    y_min = float(np.min(mic_view))
    y_max = float(np.max(mic_view))
    if y_max <= y_min:
        y_max = y_min + 1.0

    def map_x(idx: float) -> float:
        return chart_x + 20.0 + (idx / max(1.0, float(mic_view.size - 1))) * (chart_w - 40.0)

    def map_y(value: float) -> float:
        return chart_y + chart_h - 92.0 - (value - y_min) / (y_max - y_min) * (chart_h - 140.0)

    mic_points = [(map_x(float(i)), map_y(float(v))) for i, v in enumerate(mic_view.tolist())]

    tone_mag_before = float(stats["before"]["tone_mag_db"])
    tone_mag_during = float(stats["during"]["tone_mag_db"])
    tone_mag_after = float(stats["after"]["tone_mag_db"])
    mag_min = min(tone_mag_before, tone_mag_during, tone_mag_after)
    mag_max = max(tone_mag_before, tone_mag_during, tone_mag_after)
    if mag_max <= mag_min:
        mag_max = mag_min + 1.0

    bar_top = chart_y + 380.0
    bar_bottom = chart_y + chart_h - 70.0
    bar_height = bar_bottom - bar_top
    bar_width = 96.0
    bar_xs = [chart_x + 90.0, chart_x + 240.0, chart_x + 390.0]
    bars = [
        ("pre", tone_mag_before, "#33658a"),
        ("tone", tone_mag_during, "#6a994e"),
        ("post", tone_mag_after, "#b56576"),
    ]

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
        '<rect x="0" y="0" width="1200" height="720" fill="#f7f3ea" />',
        _svg_rect(0, 0, 1200, header_h, fill="#17302d"),
        _svg_text(36, 34, "Phone Noise Lab Measurement", size=28, fill="#ffffff"),
        _svg_text(
            36,
            60,
            f"Phone tone {float(phone.get('frequency_hz', 120.0)):.1f} Hz | tone delta {float(stats['tone_mag_delta_db']):.2f} dB | wideband delta {float(stats['wideband_delta_db']):.2f} dB",
            size=15,
            fill="#d4e6df",
        ),
        _svg_rect(left_x, left_y, left_w, left_h, fill="#fffdf9", stroke="#d7d0c6"),
        _svg_rect(chart_x, chart_y, chart_w, chart_h, fill="#ffffff", stroke="#d7d0c6"),
        _svg_text(left_x + 20, left_y + 28, "Run Summary", size=22, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 54, f"Command id: {phone.get('command_id', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 76, f"Kind: {phone.get('kind', 'unknown')}", size=12),
        _svg_text(left_x + 20, left_y + 98, f"Audio URL: {phone.get('audio_url', '<none>')}", size=11),
        _svg_text(left_x + 20, left_y + 120, f"Sample rate: {sample_rate}", size=12),
        _svg_text(left_x + 20, left_y + 142, f"Input device: {report.get('config', {}).get('input_device', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 164, f"Pre samples: {pre_samples}", size=12),
        _svg_text(left_x + 20, left_y + 186, f"Tone samples: {tone_samples}", size=12),
        _svg_text(left_x + 20, left_y + 208, f"Post samples: {post_samples}", size=12),
        _svg_text(left_x + 20, left_y + 240, "Artifacts", size=16, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 262, f"config: {report.get('config_file', 'config.json')}", size=11),
        _svg_text(left_x + 20, left_y + 282, f"command log: {report.get('phone_command_log_file', 'phone_command_log.jsonl')}", size=11),
        _svg_text(left_x + 20, left_y + 302, f"mic: {mic_file}", size=11),
        _svg_text(left_x + 20, left_y + 322, f"report: {report.get('report_file', 'report.json')}", size=11),
        _svg_text(left_x + 20, left_y + 342, f"svg: {report.get('summary_svg', 'phone_noise_lab_summary.svg')}", size=11),
        _svg_text(chart_x + 20, chart_y + 28, "Mic preview and tone window bars", size=22, fill="#17302d"),
        _svg_text(chart_x + 20, chart_y + 54, "The waveform preview shows the recorded microphone signal. The bars compare tone energy across windows.", size=12),
    ]

    svg.append(f'<line x1="{chart_x + 20:.2f}" y1="{chart_y + chart_h - 74:.2f}" x2="{chart_x + chart_w - 20:.2f}" y2="{chart_y + chart_h - 74:.2f}" stroke="#e1d7c8" />')
    svg.append(_svg_polyline(mic_points, stroke="#33658a", width=2.0))
    svg.append(_svg_text(chart_x + 20, chart_y + chart_h - 48, f"Mic preview ({mic_view.size} samples)", size=11, fill="#57606d"))

    for x, (label, value, color) in zip(bar_xs, bars):
        normalized = (value - mag_min) / (mag_max - mag_min)
        normalized = float(np.clip(normalized, 0.0, 1.0))
        bar_h = 12.0 + normalized * (bar_height - 12.0)
        svg.append(_svg_rect(x, bar_bottom - bar_h, bar_width, bar_h, fill=color))
        svg.append(_svg_text(x + bar_width / 2.0, bar_bottom + 20.0, label, size=12, anchor="middle"))
        svg.append(_svg_text(x + bar_width / 2.0, bar_bottom - bar_h - 8.0, f"{value:.1f} dB", size=11, anchor="middle"))

    svg.append(_svg_text(chart_x + 20, chart_y + 360, "Tone energy comparison", size=16, fill="#17302d"))
    trace_path = run_dir / "phone_noise_lab_summary.svg"
    trace_path.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    return trace_path


def write_json(path: Path, payload: dict[str, object]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
