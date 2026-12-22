#!/usr/bin/env python3
"""Explore rawer phone mic capture modes by iterating through Android audio sources."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import re
import select
import socket
import urllib.request

import sounddevice as sd
import threading
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import (
    Candidate,
    SineCallback,
    ToneState,
    collect_score,
    low_frequency_estimate_from_status,
    numeric_or_none,
)
from src.phone_noise_lab import (
    build_mic_meter_command,
    make_command_id,
    resolve_sounddevice_output_device_spec,
    post_phone_command,
    wait_for_phone_app_ready,
    write_json,
)
from src.phone_lab_setup import ensure_macos_output_volume

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"

UNSUPPORTED_AUDIO_SOURCES = ("mic", "camcorder")

# Standard Android AudioSource values that this device actually accepts as live mic
# sources. `mic` and `camcorder` are excluded because on the LG H870 the app falls
# back to the previous source instead of taking them, so the source-confirmation
# gate in the explorer always rejects them and the tone probe is skipped. See
# docs/experiments/2026-06-09_09-01_phone_mic_mode_full_sweep.md for the evidence.
# See: https://developer.android.com/reference/android/media/MediaRecorder.AudioSource
AUDIO_SOURCES = [
    "default",
    "unprocessed",
    "voice_recognition",
    "voice_communication",
    "voice_performance",
]



class WhiteNoiseState:
    """Thread-safe amplitude gate for a band-limited white-noise stream."""

    def __init__(self, amplitude: float = 0.0) -> None:
        self.amplitude = float(amplitude)
        self._lock = threading.Lock()

    def set(self, amplitude: float) -> None:
        with self._lock:
            self.amplitude = float(amplitude)


class WhiteNoiseCallback:
    """Band-limited white noise via a pre-generated random buffer that loops."""

    def __init__(
        self,
        state: WhiteNoiseState,
        sample_rate: int,
        *,
        low_hz: float = 80.0,
        high_hz: float = 4000.0,
        buffer_seconds: float = 2.0,
        seed: int = 0xB16B00B5,
    ) -> None:
        self.state = state
        self.sample_rate = int(sample_rate)
        self.low_hz = float(low_hz)
        self.high_hz = float(high_hz)
        length = max(64, int(sample_rate * buffer_seconds))
        rng = np.random.default_rng(seed)
        white = rng.standard_normal(length).astype(np.float32)
        spectrum = np.fft.rfft(white)
        freqs = np.fft.rfftfreq(length, d=1.0 / float(sample_rate))
        mask = (freqs >= self.low_hz) & (freqs <= self.high_hz)
        spectrum[~mask] = 0.0
        filtered = np.fft.irfft(spectrum, n=length).astype(np.float32)
        peak = float(np.max(np.abs(filtered))) or 1.0
        self.buffer = (filtered / peak).astype(np.float32)
        self.index = 0

    def __call__(self, outdata: np.ndarray, frames: int, _time, status) -> None:
        if status:
            print(f"audio callback status: {status}", flush=True)
        amplitude = self.state.amplitude
        n = len(self.buffer)
        if self.index + frames <= n:
            chunk = self.buffer[self.index : self.index + frames]
            self.index = (self.index + frames) % n
        else:
            head = n - self.index
            chunk = np.concatenate([self.buffer[self.index:], self.buffer[: frames - head]])
            self.index = (self.index + frames) % n
        chunk = (chunk * amplitude).astype(np.float32, copy=False)
        outdata[: frames, 0] = chunk
        outdata[: frames, 1] = chunk


def _band_levels_in_range(
    telemetry: dict[str, Any] | None,
    low_hz: float,
    high_hz: float,
) -> list[float]:
    """Return magnitudes for any band overlapping [low_hz, high_hz].

    The phone app publishes two parallel telemetry blocks. ``low_frequency_telemetry``
    holds the per-target tone data (no band_levels), while
    ``raw_low_frequency_telemetry`` is the full band-level scan. We prefer the
    raw block so broadband scoring can span 80-4000 Hz even when the active
    tone target is a single frequency.
    """
    if not isinstance(telemetry, dict):
        return []
    raw = telemetry.get("raw_low_frequency_telemetry")
    if isinstance(raw, dict) and isinstance(raw.get("band_levels"), list):
        bands = raw["band_levels"]
    else:
        bands = telemetry.get("band_levels")
    if not isinstance(bands, list):
        return []
    out: list[float] = []
    for band in bands:
        if not isinstance(band, dict):
            continue
        b_lo = float(band.get("low_hz", 0.0))
        b_hi = float(band.get("high_hz", 0.0))
        # Keep bands whose [low_hz, high_hz] strictly overlaps [low_hz, high_hz].
        if b_hi <= low_hz or b_lo >= high_hz:
            continue
        mag = band.get("magnitude_dbfs")
        if isinstance(mag, (int, float)):
            out.append(float(mag))
    return out


def compute_broadband_snr(
    ambient_sample: dict[str, Any] | None,
    tone_sample: dict[str, Any] | None,
    *,
    low_hz: float,
    high_hz: float,
) -> dict[str, Any]:
    """Return broadband in-band magnitude delta (dB) between ambient and noise-on samples."""
    if not isinstance(ambient_sample, dict) or not isinstance(tone_sample, dict):
        return {"broadband_delta_db": None, "ambient_band_mean_dbfs": None, "tone_band_mean_dbfs": None}
    amb_tel = ambient_sample.get("low_frequency_telemetry")
    tone_tel = tone_sample.get("low_frequency_telemetry")
    amb_bands = _band_levels_in_range(amb_tel, low_hz, high_hz)
    tone_bands = _band_levels_in_range(tone_tel, low_hz, high_hz)
    if not amb_bands or not tone_bands:
        return {"broadband_delta_db": None, "ambient_band_mean_dbfs": None, "tone_band_mean_dbfs": None}
    amb_mean = float(np.mean(amb_bands))
    tone_mean = float(np.mean(tone_bands))
    return {
        "broadband_delta_db": tone_mean - amb_mean,
        "ambient_band_mean_dbfs": amb_mean,
        "tone_band_mean_dbfs": tone_mean,
    }


def run_command(cmd: list[str], *, label: str) -> subprocess.CompletedProcess[str]:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout_sec) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload if isinstance(payload, dict) else {}
    except Exception as exc:
        print(f"[fetch] error connecting to {url}: {exc}")
        return {}




def _iter_state_snapshots(
    server_url: str,
    *,
    idle_timeout_sec: float = 15.0,
    connect_timeout_sec: float = 2.0,
    deadline: float | None = None,
):
    """Yield ``/api/state-stream`` snapshots as parsed dicts.

    The phone noise lab server pushes via Server-Sent Events whenever the
    current command changes or the phone heartbeats, so the caller does not
    have to poll. ``idle_timeout_sec`` bounds the time we will wait for the
    next push before bailing out so the iterator can be combined with an
    outer deadline in the caller. ``deadline`` is an absolute monotonic
    timestamp; the iterator stops once it is reached.
    """
    import http.client
    from urllib.parse import urlparse

    parsed = urlparse(server_url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"unsupported server URL scheme: {parsed.scheme!r}")
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    conn_cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(host, port, timeout=connect_timeout_sec)
    base_path = parsed.path.rstrip("/")
    path = f"{base_path}/api/state-stream" if base_path else "/api/state-stream"
    try:
        conn.request(
            "GET",
            path,
            headers={
                "Accept": "text/event-stream",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(
                f"state stream returned HTTP {response.status} {response.reason}"
            )
        sse_buffer = b""
        raw_buffer = bytearray()
        started = time.monotonic()
        last_read = started
        sock = conn.sock
        sock.setblocking(False)
        while True:
            now = time.monotonic()
            if deadline is not None and now >= deadline:
                return
            remaining_idle = idle_timeout_sec - (now - last_read)
            if remaining_idle <= 0:
                return
            if (now - started) > idle_timeout_sec * 4:
                return
            select_timeout = min(remaining_idle, 0.5)
            rlist, _, _ = select.select([sock], [], [], select_timeout)
            if not rlist:
                continue
            try:
                chunk = sock.recv(4096)
            except BlockingIOError:
                continue
            except (ConnectionResetError, BrokenPipeError):
                return
            if not chunk:
                return
            raw_buffer.extend(chunk)
            last_read = time.monotonic()
            chunks, raw_buffer = _decode_chunked_block(raw_buffer)
            for data in chunks:
                sse_buffer += data
            # Process every complete event block currently in the buffer.
            # An event block is a sequence of lines separated by blank lines.
            # Per the SSE spec, a line without a field name is a continuation
            # of the previous data field, so we accumulate the data payload by
            # resetting on each new "data:" line and appending on continuation
            # lines.
            while b"\n\n" in sse_buffer:
                ev, sse_buffer = sse_buffer.split(b"\n\n", 1)
                payload_parts: list[bytes] = []
                in_data = False
                for line in ev.splitlines():
                    if line.startswith(b"data:"):
                        payload_parts.append(line[5:].lstrip())
                        in_data = True
                    elif in_data:
                        # Continuation of the previous data field (the server
                        # uses indent=2 so JSON spans many lines).
                        payload_parts.append(line)
                if not payload_parts:
                    continue
                payload = b"\n".join(payload_parts)
                try:
                    snapshot = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if isinstance(snapshot, dict):
                    yield snapshot
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _decode_chunked_block(buf: bytearray) -> tuple[list[bytes], bytearray]:
    """Decode as much of the HTTP/1.1 chunked body in ``buf`` as possible.

    Returns a list of complete chunk data blocks plus the remaining buffer.
    The decoder is tolerant of a partial chunk-size header at the end of
    ``buf`` and will leave the tail in the buffer for the next call.
    """
    out: list[bytes] = []
    while buf:
        # Find the chunk-size line (e.g. "e8b\r\n").
        m = re.search(rb"\A([0-9a-fA-F]+)\r\n", buf)
        if not m:
            # Maybe the size header is split; bail until more data arrives.
            break
        size_hex = m.group(1)
        try:
            size = int(size_hex, 16)
        except ValueError:
            break
        if size == 0:
            # End of chunked body; drop the trailing CRLF if present.
            consumed = m.end()
            while consumed < len(buf) and buf[consumed:consumed + 1] in (b"\r", b"\n"):
                consumed += 1
            del buf[:consumed]
            return out, buf
        chunk_start = m.end()
        chunk_end = chunk_start + size
        # Need the chunk data plus the trailing CRLF.
        if len(buf) < chunk_end + 2:
            break
        out.append(bytes(buf[chunk_start:chunk_end]))
        del buf[:chunk_end + 2]
    return out, buf


def _mic_meter_matches(mic_meter: dict, source: str) -> bool:
    active_config = mic_meter.get("active_mic_config")
    is_streaming = bool(mic_meter.get("is_streaming"))
    rms = mic_meter.get("rms_dbfs")
    telemetry = mic_meter.get("low_frequency_estimate")
    return (
        isinstance(active_config, dict)
        and active_config.get("audio_source") == source
        and is_streaming
        and isinstance(rms, (int, float))
        and rms > -100.0
        and telemetry is not None
    )


def wait_for_requested_mic_source(
    server_url: str,
    source: str,
    *,
    timeout_sec: float,
    poll_sec: float = 0.25,  # retained for backwards-compatible CLI surface
) -> dict[str, Any]:
    """Wait until the requested mic source is active AND the recorder is
    actually producing telemetry (low_frequency_estimate is non-null and rms is
    above the -120 dBFS warmup silence). This catches the case where the host
    has remounted but the first buffer has not yet been processed.

    Pushes via ``/api/state-stream`` when the SSE stream is reachable, with a
    ``/api/phone-heartbeat`` polling fallback.
    """
    deadline = time.time() + timeout_sec
    # Keep the SSE wait short so the polling fallback always has time to run.
    sse_idle_sec = max(0.1, min(timeout_sec * 0.5, 2.0))
    push_iter = _iter_state_snapshots(server_url, idle_timeout_sec=sse_idle_sec, deadline=deadline)
    last_status: dict[str, Any] | None = None
    try:
        for snapshot in push_iter:
            status = snapshot.get("phone_client_status") or {}
            if not isinstance(status, dict):
                status = {}
            mic_meter = status.get("mic_meter") or {}
            if not isinstance(mic_meter, dict):
                mic_meter = {}
            if _mic_meter_matches(mic_meter, source):
                return mic_meter
            last_status = mic_meter
            if time.time() >= deadline:
                break
    except Exception as exc:
        print(f"[mic-source] SSE push unavailable, falling back to polling: {exc}")
    while time.time() < deadline:
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        status = heartbeat.get("status", {})
        mic_meter = status.get("mic_meter", {})
        if not isinstance(mic_meter, dict):
            mic_meter = {}
        if _mic_meter_matches(mic_meter, source):
            return mic_meter
        last_status = mic_meter
        time.sleep(poll_sec)
    raise RuntimeError(
        f"mic source {source!r} did not become active and streaming before timeout: {last_status or '<missing>'}"
    )


def wait_for_phone_state_command_kind(
    server_url: str,
    command_kind: str,
    *,
    timeout_sec: float,
    poll_sec: float = 0.25,  # retained for backwards-compatible CLI surface
) -> dict[str, Any]:
    """Wait until ``/api/state`` shows ``current_command.kind == command_kind``.

    Pushes via ``/api/state-stream`` when the SSE stream is reachable, with a
    ``/api/state`` polling fallback.
    """
    deadline = time.time() + timeout_sec
    sse_idle_sec = max(0.1, min(timeout_sec * 0.5, 2.0))
    push_iter = _iter_state_snapshots(server_url, idle_timeout_sec=sse_idle_sec, deadline=deadline)
    last_status: dict[str, Any] | None = None
    try:
        for snapshot in push_iter:
            current_command = snapshot.get("current_command") or {}
            if isinstance(current_command, dict) and current_command.get("kind") == command_kind:
                return snapshot
            last_status = snapshot
            if time.time() >= deadline:
                break
    except Exception as exc:
        print(f"[state-kind] SSE push unavailable, falling back to polling: {exc}")
    while time.time() < deadline:
        state = fetch_json(f"{server_url}/api/state")
        current_command = state.get("current_command", {})
        if isinstance(current_command, dict) and current_command.get("kind") == command_kind:
            return state if isinstance(state, dict) else {}
        last_status = state if isinstance(state, dict) else None
        time.sleep(poll_sec)
    raise RuntimeError(
        f"phone state did not report command kind {command_kind!r} before timeout: {last_status or '<missing>'}"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_mic_mode_explorer")
    parser.add_argument("--capture-sec", type=float, default=0.5)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--sources", nargs="+", default=AUDIO_SOURCES, help="List of Android audio sources to explore")
    parser.add_argument("--tone-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--tone-frequency-hz", type=float, default=180.0)
    parser.add_argument("--tone-amplitude", type=float, default=0.04)
    parser.add_argument("--tone-sample-rate", type=int, default=44100)
    parser.add_argument("--tone-mac-output-volume", type=int, default=70)
    parser.add_argument("--tone-warmup-sec", type=float, default=0.5)
    parser.add_argument("--tone-measure-sec", type=float, default=1.5)
    parser.add_argument("--tone-poll-sec", type=float, default=0.25)
    parser.add_argument("--min-tone-delta-db", type=float, default=6.0)
    parser.add_argument("--frequencies", type=float, nargs="+", default=[180.0], help="Tone frequencies (Hz) to probe per source")
    parser.add_argument("--repeats", type=int, default=1, help="Number of times to repeat the per-source tone probe")
    parser.add_argument("--broadband-amplitude", type=float, default=0.04, help="Amplitude of the broadband white-noise probe burst")
    parser.add_argument("--broadband-duration", type=float, default=0.5, help="Duration of the broadband probe burst in seconds")
    parser.add_argument("--broadband-low-hz", type=float, default=80.0, help="Low cutoff for the broadband probe band")
    parser.add_argument("--broadband-high-hz", type=float, default=4000.0, help="High cutoff for the broadband probe band")
    parser.add_argument("--summary-out", default=None, help="Optional path for the aggregated summary JSON")
    parser.add_argument("--skip-prep", action="store_true", help="Skip the prep step (server restart, adb reverse, app launch) and use whatever is already running")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    args = parser.parse_args()
    _unsupported = [s for s in args.sources if s in UNSUPPORTED_AUDIO_SOURCES]
    if _unsupported:
        print(
            f"[warn] dropping unsupported audio source(s) {_unsupported!r}; the phone falls back instead of switching. See docs/experiments/2026-06-09_09-01_phone_mic_mode_full_sweep.md.",
            flush=True,
        )
        args.sources = [s for s in args.sources if s not in UNSUPPORTED_AUDIO_SOURCES]
        if not args.sources:
            parser.error("no supported audio sources remain after dropping unsupported ones")
    return args


def measure_tone_response(
    source: str,
    *,
    server_url: str,
    tone_output_device: str,
    tone_frequency_hz: float,
    tone_amplitude: float,
    tone_sample_rate: int,
    tone_mac_output_volume: int,
    tone_warmup_sec: float,
    tone_measure_sec: float,
    tone_poll_sec: float,
    min_tone_delta_db: float,
    broadband_amplitude: float = 0.0,
    broadband_duration: float = 0.5,
    broadband_low_hz: float = 80.0,
    broadband_high_hz: float = 4000.0,
) -> dict[str, Any]:
    tone_device_index, tone_device_name = resolve_sounddevice_output_device_spec(
        tone_output_device,
        role="tone",
    )
    mac_volume_result = ensure_macos_output_volume(tone_mac_output_volume)
    post_phone_command(
        server_url,
        build_mic_meter_command(
            True,
            mic_config={"audio_source": source},
            target_tone_frequency_hz=tone_frequency_hz,
        ),
    )
    wait_for_phone_app_ready(server_url, require_fresh=True)
    wait_for_requested_mic_source(server_url, source, timeout_sec=30.0)

    tone_state = ToneState(tone_frequency_hz, 0.0, 0.0)
    ambient_score: dict[str, Any] | None = None
    tone_score: dict[str, Any] | None = None
    stream = sd.OutputStream(
        device=tone_device_index,
        channels=2,
        samplerate=tone_sample_rate,
        dtype="float32",
        callback=SineCallback(tone_state, tone_sample_rate),
    )
    with stream:
        tone_state.set(tone_frequency_hz, 0.0, 0.0)
        time.sleep(tone_warmup_sec)
        ambient_score = collect_score(
            server_url=server_url,
            duration_sec=tone_measure_sec,
            poll_sec=tone_poll_sec,
            phase=f"{source}_tone_ambient",
            candidate=Candidate(tone_frequency_hz, 0.0, 0.0),
        )
        tone_state.set(tone_frequency_hz, tone_amplitude, 0.0)
        time.sleep(tone_warmup_sec)
        tone_score = collect_score(
            server_url=server_url,
            duration_sec=tone_measure_sec,
            poll_sec=tone_poll_sec,
            phase=f"{source}_tone_{tone_amplitude:g}",
            candidate=Candidate(tone_frequency_hz, tone_amplitude, 0.0),
        )

    ambient_rms = numeric_or_none(ambient_score.get("rms_mean_dbfs")) if ambient_score is not None else None
    ambient_tone = numeric_or_none(ambient_score.get("tone_mag_mean_dbfs")) if ambient_score is not None else None
    tone_rms = numeric_or_none(tone_score.get("rms_mean_dbfs")) if tone_score is not None else None
    tone_tone = numeric_or_none(tone_score.get("tone_mag_mean_dbfs")) if tone_score is not None else None
    rms_delta_db = tone_rms - ambient_rms if tone_rms is not None and ambient_rms is not None else None
    tone_delta_db = tone_tone - ambient_tone if tone_tone is not None and ambient_tone is not None else None
    heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
    estimate = low_frequency_estimate_from_status(heartbeat.get("status", {}))
    visible = isinstance(tone_delta_db, (int, float)) and tone_delta_db >= min_tone_delta_db
    broadband_score: dict[str, Any] | None = None
    if broadband_amplitude > 0.0:
        noise_state = WhiteNoiseState(0.0)
        noise_stream = sd.OutputStream(
            device=tone_device_index,
            channels=2,
            samplerate=tone_sample_rate,
            dtype="float32",
            callback=WhiteNoiseCallback(
                noise_state,
                tone_sample_rate,
                low_hz=broadband_low_hz,
                high_hz=broadband_high_hz,
            ),
        )
        with noise_stream:
            noise_state.set(0.0)
            time.sleep(tone_warmup_sec)
            ambient_bb = collect_score(
                server_url=server_url,
                duration_sec=broadband_duration,
                poll_sec=tone_poll_sec,
                phase=f"{source}_bb_ambient",
                candidate=Candidate(tone_frequency_hz, 0.0, 0.0),
            )
            noise_state.set(broadband_amplitude)
            time.sleep(tone_warmup_sec)
            tone_bb = collect_score(
                server_url=server_url,
                duration_sec=broadband_duration,
                poll_sec=tone_poll_sec,
                phase=f"{source}_bb_{broadband_amplitude:g}",
                candidate=Candidate(tone_frequency_hz, broadband_amplitude, 0.0),
            )
        broadband_score = {
            "broadband_amplitude": broadband_amplitude,
            "broadband_duration_sec": broadband_duration,
            "broadband_low_hz": broadband_low_hz,
            "broadband_high_hz": broadband_high_hz,
            "ambient": ambient_bb,
            "tone": tone_bb,
            **compute_broadband_snr(
                ambient_bb.get("samples", [None])[-1] if isinstance(ambient_bb, dict) else None,
                tone_bb.get("samples", [None])[-1] if isinstance(tone_bb, dict) else None,
                low_hz=broadband_low_hz,
                high_hz=broadband_high_hz,
            ),
        }

    return {
        "tone_output_device": tone_device_index,
        "tone_output_device_name": tone_device_name,
        "tone_frequency_hz": float(tone_frequency_hz),
        "tone_amplitude": float(tone_amplitude),
        "tone_sample_rate": int(tone_sample_rate),
        "tone_mac_output_volume": int(tone_mac_output_volume),
        "tone_mac_output_volume_result": mac_volume_result,
        "ambient_score": ambient_score,
        "tone_score": tone_score,
        "ambient_rms_dbfs": ambient_rms,
        "ambient_tone_mag_dbfs": ambient_tone,
        "tone_rms_dbfs": tone_rms,
        "tone_tone_mag_dbfs": tone_tone,
        "rms_delta_db": rms_delta_db,
        "tone_delta_db": tone_delta_db,
        "tone_visible": bool(visible),
        "low_frequency_estimate": estimate,
        "broadband_score": broadband_score,
    }


def explore_mode(
    source: str,
    *,
    server_url: str,
    sample_rate: int,
    capture_sec: float,
    wait_sec: float,
    tone_output_device: str,
    tone_frequency_hz: float,
    tone_amplitude: float,
    tone_sample_rate: int,
    tone_mac_output_volume: int,
    tone_warmup_sec: float,
    tone_measure_sec: float,
    tone_poll_sec: float,
    min_tone_delta_db: float,
    broadband_amplitude: float = 0.0,
    broadband_duration: float = 0.5,
    broadband_low_hz: float = 80.0,
    broadband_high_hz: float = 4000.0,
    repeat_index: int = 0,
    frequency_label: str | None = None,
) -> dict[str, Any]:
    label_freq = f" @ {frequency_label} Hz" if frequency_label else f" @ {tone_frequency_hz:g} Hz"
    label_rep = f" [repeat {repeat_index + 1}]" if repeat_index else ""
    print(f"\n>>> Exploring mode: {source}{label_freq}{label_rep}", flush=True)

    capture_id = make_command_id(f"raw_{source}")
    capture_label = f"explorer_{source}"

    post_phone_command(server_url, build_mic_meter_command(False))
    wait_for_phone_state_command_kind(server_url, "disable_mic_meter", timeout_sec=max(2.0, wait_sec / 3.0))
    time.sleep(min(1.0, max(0.25, wait_sec / 12.0)))

    command = build_mic_meter_command(
        True,
        mic_config={"audio_source": source},
        raw_capture={
            "enabled": True,
            "capture_id": capture_id,
            "label": capture_label,
            "sample_rate": sample_rate,
            "target_duration_sec": capture_sec,
        },
    )

    print(f"[{source}] sending enable_mic_meter command...", flush=True)
    post_phone_command(server_url, command)

    # Wait for the phone to report the new mode and finish capture
    deadline = time.time() + wait_sec
    captured_status: dict[str, Any] | None = None

    print(f"[{source}] waiting for capture and status reporting...", flush=True)
    while time.time() < deadline:
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        status = heartbeat.get("status", {})
        mic_meter = status.get("mic_meter", {})

        # Check if the requested source is active
        active_config = mic_meter.get("active_mic_config")
        if not isinstance(active_config, dict):
            active_config = {}
        if active_config.get("audio_source") == source:
            raw_capture = mic_meter.get("raw_audio_capture")
            if isinstance(raw_capture, dict) and raw_capture.get("capture_id") == capture_id and (
                raw_capture.get("uploaded") or raw_capture.get("error")
            ):
                captured_status = mic_meter
                print(f"[{source}] capture completed (uploaded={raw_capture.get('uploaded')})", flush=True)
                break

        time.sleep(1.0)

    if not captured_status:
        print(f"[{source}] TIMEOUT waiting for capture", flush=True)
        # Try to get whatever status we have
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        captured_status = heartbeat.get("status", {}).get("mic_meter")

    print(f"[{source}] running tone probe...", flush=True)
    try:
        tone_probe = measure_tone_response(
            source,
            server_url=server_url,
            tone_output_device=tone_output_device,
            tone_frequency_hz=tone_frequency_hz,
            tone_amplitude=tone_amplitude,
            tone_sample_rate=tone_sample_rate,
            tone_mac_output_volume=tone_mac_output_volume,
            tone_warmup_sec=tone_warmup_sec,
            tone_measure_sec=tone_measure_sec,
            tone_poll_sec=tone_poll_sec,
            min_tone_delta_db=min_tone_delta_db,
            broadband_amplitude=broadband_amplitude,
            broadband_duration=broadband_duration,
            broadband_low_hz=broadband_low_hz,
            broadband_high_hz=broadband_high_hz,
        )
    except Exception as exc:
        tone_probe = {
            "tone_output_device_name": tone_output_device,
            "tone_frequency_hz": float(tone_frequency_hz),
            "tone_amplitude": float(tone_amplitude),
            "tone_visible": False,
            "error": str(exc),
        }
        print(f"[{source}] tone probe failed: {exc}", flush=True)

    return {
        "source": source,
        "frequency_hz": float(tone_frequency_hz),
        "repeat_index": int(repeat_index),
        "captured_status": captured_status,
        "tone_probe": tone_probe,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def build_prepare_command(args: argparse.Namespace, prep_dir: Path) -> list[str]:
    cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--run-dir",
        str(prep_dir),
        "--restart-phone-server",
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--server-port",
        str(args.server_port),
    ]
    if not getattr(args, "skip_phone_media_volume_calibration", False) and getattr(args, "phone_media_volume_steps_from_min", None) is not None:
        cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(getattr(args, "phone_media_volume_steps_from_min", None)),
            ]
        )
    return cmd


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_mic_mode_explorer")
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"--- Phone Mic Mode Explorer ---")
    print(f"Run directory: {run_dir}")

    if not args.skip_prep:
        # Prepare the testbed
        prep_dir = run_dir / "prep"
        prep_dir.mkdir(parents=True, exist_ok=True)
        prep_cmd = build_prepare_command(args, prep_dir)
        run_command(prep_cmd, label="prepare")

    # Get initial state
    state = fetch_json(f"{args.server_url}/api/state")
    sample_rate = int(state.get("sample_rate") or 48000)

    # Wait for phone
    print("Waiting for phone to be ready...")
    wait_for_phone_app_ready(args.server_url, timeout_sec=args.wait_sec, require_fresh=True)

    results = []
    for frequency_hz in args.frequencies:
        for source in args.sources:
            for repeat_index in range(args.repeats):
                result = explore_mode(
                    source,
                    server_url=args.server_url,
                    sample_rate=sample_rate,
                    capture_sec=args.capture_sec,
                    wait_sec=args.wait_sec,
                    tone_output_device=args.tone_output_device,
                    tone_frequency_hz=float(frequency_hz),
                    tone_amplitude=args.tone_amplitude,
                    tone_sample_rate=args.tone_sample_rate,
                    tone_mac_output_volume=args.tone_mac_output_volume,
                    tone_warmup_sec=args.tone_warmup_sec,
                    tone_measure_sec=args.tone_measure_sec,
                    tone_poll_sec=args.tone_poll_sec,
                    min_tone_delta_db=args.min_tone_delta_db,
                    broadband_amplitude=args.broadband_amplitude,
                    broadband_duration=args.broadband_duration,
                    broadband_low_hz=args.broadband_low_hz,
                    broadband_high_hz=args.broadband_high_hz,
                    repeat_index=repeat_index,
                    frequency_label=f"{frequency_hz:g}",
                )
                results.append(result)

    # Final report
    report = {
        "started_at": started_at.isoformat(),
        "args": vars(args),
        "results": results,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }

    report_path = run_dir / "report.json"
    write_json(report_path, report)

    print(f"\n--- Exploration Finished ---")
    print(f"Report saved to: {report_path}")

    # Summary table
    print("\nSummary:")
    print(f"{'Source':<20} | {'Active Source':<20} | {'AGC':<5} | {'NS':<5} | {'AEC':<5} | {'Tone Δ':<8} | {'Status'}")
    print("-" * 100)
    for res in results:
        src = res["source"]
        status = res["captured_status"] or {}
        tone_probe = res.get("tone_probe") or {}
        active_config = status.get("active_mic_config")
        if not isinstance(active_config, dict):
            active_config = {}
        active_src = active_config.get("audio_source", "unknown")
        effects = status.get("audio_effects") or {}
        agc = "ON" if effects.get("agc_enabled") else "OFF"
        ns = "ON" if effects.get("ns_enabled") else "OFF"
        aec = "ON" if effects.get("aec_enabled") else "OFF"
        rc = status.get("raw_audio_capture") or {}
        uploaded = "OK" if rc.get("uploaded") else "FAIL"
        tone_delta = tone_probe.get("tone_delta_db")
        tone_delta_text = "n/a" if tone_delta is None else f"{float(tone_delta):.1f}"
        freq_text = f"{res.get('frequency_hz', 0):g}Hz"
        rep_text = f"r{int(res.get('repeat_index', 0)) + 1}"
        print(f"{freq_text:<7} {src:<20} | {active_src:<20} | {agc:<5} | {ns:<5} | {aec:<5} | {tone_delta_text:<8} | {uploaded} | {rep_text}")

    per_source: dict[str, dict[float, dict[str, Any]]] = {}
    for res in results:
        src = res["source"]
        freq = float(res.get("frequency_hz", 0.0))
        tone_probe = res.get("tone_probe") or {}
        bb = tone_probe.get("broadband_score") or {}
        per_source.setdefault(src, {}).setdefault(freq, {"tone_deltas": [], "broadband_deltas": []})
        td = tone_probe.get("tone_delta_db")
        bd = bb.get("broadband_delta_db")
        if isinstance(td, (int, float)):
            per_source[src][freq]["tone_deltas"].append(float(td))
        if isinstance(bd, (int, float)):
            per_source[src][freq]["broadband_deltas"].append(float(bd))
    def _median(values: list[float]) -> float | None:
        return float(np.median(values)) if values else None
    aggregated: list[dict[str, Any]] = []
    for src, by_freq in per_source.items():
        for freq, vecs in by_freq.items():
            aggregated.append({
                "source": src,
                "frequency_hz": freq,
                "n_repeats": len(vecs["tone_deltas"]),
                "tone_delta_median_db": _median(vecs["tone_deltas"]),
                "broadband_delta_median_db": _median(vecs["broadband_deltas"]),
            })
    per_source_score: list[dict[str, Any]] = []
    for src, by_freq in per_source.items():
        tone_medians = [v for v in (_median(vecs["tone_deltas"]) for vecs in by_freq.values()) if v is not None]
        bb_medians = [v for v in (_median(vecs["broadband_deltas"]) for vecs in by_freq.values()) if v is not None]
        per_source_score.append({
            "source": src,
            "tone_delta_mean_across_freqs_db": _median(tone_medians) if tone_medians else None,
            "broadband_delta_mean_across_freqs_db": _median(bb_medians) if bb_medians else None,
            "n_frequencies": len(by_freq),
        })
    per_source_score.sort(
        key=lambda row: (
            -(row["tone_delta_mean_across_freqs_db"] if row["tone_delta_mean_across_freqs_db"] is not None else -1e9),
            -(row["broadband_delta_mean_across_freqs_db"] if row["broadband_delta_mean_across_freqs_db"] is not None else -1e9),
        )
    )
    summary = {
        "started_at": started_at.isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "per_cell": aggregated,
        "per_source": per_source_score,
        "args": vars(args),
    }
    if args.summary_out:
        write_json(Path(args.summary_out), summary)
    else:
        write_json(run_dir / "summary.json", summary)

    print("\nAggregated ranking (per-source, mean across frequencies):")
    for row in per_source_score:
        td = row["tone_delta_mean_across_freqs_db"]
        bd = row["broadband_delta_mean_across_freqs_db"]
        td_s = f"{td:.1f}" if isinstance(td, (int, float)) else "n/a"
        bd_s = f"{bd:.1f}" if isinstance(bd, (int, float)) else "n/a"
        print(f"  {row['source']:<22} tone_delta_mean={td_s} dB   broadband_delta_mean={bd_s} dB")

    return 0


if __name__ == "__main__":
    sys.exit(main())
