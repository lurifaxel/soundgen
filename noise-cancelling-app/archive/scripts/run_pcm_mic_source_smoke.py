#!/usr/bin/env python3
"""Run a 1x5x1 on-device smoke for the new expo-pcm-mic-source module.

For each of the five MediaRecorder.AudioSource values the module supports, the
script arms a raw capture, posts `enable_mic_meter` with that source, waits for
the WAV to land on the server, then disables the meter and moves on. The
script writes a report.json with the per-source artifact paths so the pytest
test (or a human) can assert against them.

This is a server-driven smoke. The phone app does the actual AudioRecord work;
we just sequence commands and read back what the server stored.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    make_command_id,
    post_phone_command,
    phone_app_is_ready,
    phone_heartbeat_is_fresh,
    wait_for_phone_mic_meter_ready,
)
from src.phone_lab_preflight import find_adb
from src.phone_lab_setup import launch_phone_app


PCM_MIC_SOURCES = [
    "default",
    "unprocessed",
    "voice_recognition",
    "voice_communication",
    "voice_performance",
]

EXPECTED_APP_MARKER = "phone-noise-source-pcm-lifecycle-2026-06-17_15-43"
EXPECTED_PCM_MIC_JS_MARKER = "pcm-js-lifecycle-2026-06-17_15-43"
EXPECTED_PCM_MIC_NATIVE_MARKER = "pcm-native-lifecycle-2026-06-17_15-43"

# One 48 kHz native buffer is enough for this source smoke.
CAPTURE_DURATION_SEC = 0.02
CAPTURE_SAMPLE_RATE = 48000

# Floor for the recorded RMS, in absolute linear scale. The phone is sitting
# on the desk; the test room is not silent. -50 dBFS = 0.00316. We use a much
# looser floor of 1e-4 (-80 dBFS) so a very quiet room doesn't flake the test,
# while still catching a true "no audio captured" failure (RMS = 0).
RMS_FLOOR = 1e-4


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def fetch_phone_status(server_url: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"{server_url.rstrip('/')}/api/phone-heartbeat", timeout=2.0) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("status") or {}


def raw_capture_status(status: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(status, dict):
        return None
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict):
        return None
    capture = mic_meter.get("raw_audio_capture")
    return capture if isinstance(capture, dict) else None


def app_marker_values(status: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(status, dict):
        return {}
    runtime = status.get("pcm_mic_runtime")
    runtime_marker = None
    if isinstance(runtime, dict):
        runtime_marker = runtime.get("native_marker")
    return {
        "app_marker": status.get("app_marker"),
        "pcm_mic_js_marker": status.get("pcm_mic_js_marker"),
        "pcm_mic_native_marker": status.get("pcm_mic_native_marker") or runtime_marker,
    }


def marker_mismatches(
    status: dict[str, Any] | None,
    *,
    expected_app_marker: str,
    expected_pcm_js_marker: str,
    expected_pcm_native_marker: str,
) -> list[str]:
    observed = app_marker_values(status)
    checks = [
        ("app_marker", expected_app_marker),
        ("pcm_mic_js_marker", expected_pcm_js_marker),
        ("pcm_mic_native_marker", expected_pcm_native_marker),
    ]
    mismatches: list[str] = []
    for key, expected in checks:
        if not expected:
            continue
        actual = observed.get(key)
        if actual != expected:
            mismatches.append(f"{key} expected {expected!r}, got {actual!r}")
    return mismatches


def wait_for_expected_app_markers(
    server_url: str,
    *,
    expected_app_marker: str,
    expected_pcm_js_marker: str,
    expected_pcm_native_marker: str,
    timeout_sec: float = 20.0,
    poll_sec: float = 0.5,
) -> dict[str, Any]:
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, Any] | None = None
    last_mismatches: list[str] = []
    while time.time() < deadline:
        try:
            status = fetch_phone_heartbeat(server_url, timeout_sec=1.0)
        except Exception:
            time.sleep(poll_sec)
            continue
        last_status = dict(status)
        last_mismatches = marker_mismatches(
            last_status,
            expected_app_marker=expected_app_marker,
            expected_pcm_js_marker=expected_pcm_js_marker,
            expected_pcm_native_marker=expected_pcm_native_marker,
        )
        if not last_mismatches and phone_heartbeat_is_fresh(last_status, max_age_sec=5.0):
            return last_status
        time.sleep(poll_sec)
    raise RuntimeError(
        "phone app marker check failed: "
        + "; ".join(last_mismatches or ["no fresh heartbeat"])
        + f"; last_status={last_status}",
    )


def prepare_testbed(
    server_url: str,
    mac_output: str,
    *,
    phone_media_volume_steps_from_min: int | None = None,
    skip_phone_media_volume_calibration: bool = False,
) -> None:
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "prepare_phone_testbed.py"),
        "--server-url",
        server_url,
        "--public-base-url",
        server_url,
        "--run-dir",
        str(ROOT / "runs" / "pcm_mic_source_prep"),
        "--mac-output",
        mac_output,
    ]
    if not skip_phone_media_volume_calibration and phone_media_volume_steps_from_min is not None:
        cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(phone_media_volume_steps_from_min),
            ]
        )
    run_command(cmd, label="prepare-phone-testbed")


def arm_capture_for_source(
    server_url: str,
    source: str,
) -> dict[str, Any]:
    """Send enable_mic_meter for a single source with a short raw_capture window."""
    capture_id = f"smoke_{source}"
    raw_capture = {
        "enabled": True,
        "capture_id": capture_id,
        "label": f"pcm_mic_source_smoke/{source}",
        "sample_rate": CAPTURE_SAMPLE_RATE,
        "target_duration_sec": CAPTURE_DURATION_SEC,
    }
    command = build_mic_meter_command(
        enabled=True,
        mic_config={"audio_source": source},
        raw_capture=raw_capture,
    )
    post_phone_command(server_url, command)
    return {
        "capture_id": capture_id,
        "raw_capture": raw_capture,
        "command_id": command["command_id"],
    }


def enable_mic_source(server_url: str, source: str) -> None:
    command = build_mic_meter_command(
        enabled=True,
        mic_config={"audio_source": source},
    )
    post_phone_command(server_url, command)


def disable_mic_meter(server_url: str) -> None:
    command = build_mic_meter_command(enabled=False)
    try:
        post_phone_command(server_url, command)
    except Exception as exc:  # noqa: BLE001 - best effort cleanup
        print(f"[disable] failed (non-fatal): {exc}", flush=True)


def wait_for_capture_upload(
    server_url: str,
    capture_id: str,
    *,
    timeout_sec: float = 30.0,
    poll_sec: float = 0.5,
) -> dict[str, Any]:
    """Poll the phone heartbeat for the raw_audio_capture to report uploaded=True.

    On the LG H870 (and other devices where the native `AudioRecord` only
    delivers a single short buffer per host lifetime), the JS-side auto-upload
    timer does not always fire while the meter is streaming. The cleanup
    hook that runs on meter disable does fire reliably, so once we see any
    samples land we send a brief disable+enable to force the cleanup upload
    while keeping the capture_id intact. The new enable then re-arms a fresh
    capture for the same id (replacing the just-uploaded one with an empty
    placeholder), which is what we want.
    """
    deadline = time.time() + float(timeout_sec)
    last: dict[str, Any] | None = None
    kick_at = time.time() + 2.0
    while time.time() < deadline:
        try:
            status = fetch_phone_status(server_url)
            capture = raw_capture_status(status)
            if capture and capture.get("capture_id") == capture_id:
                last = capture
                if (
                    capture.get("uploaded") is True
                    and capture.get("wav_path")
                    and capture.get("metadata_path")
                ):
                    return capture
                if capture.get("upload_error"):
                    raise RuntimeError(
                        f"raw capture {capture_id} failed server-side: {capture.get('upload_error')}",
                    )
                if (
                    time.time() >= kick_at
                    and int(capture.get("sample_count", 0) or 0) > 0
                ):
                    print(
                        f"[smoke] kicking meter to force-upload partial capture {capture_id} "
                        f"({capture.get('sample_count')}/{capture.get('target_sample_count')})",
                        flush=True,
                    )
                    disable_mic_meter(server_url)
                    kick_at = time.time() + 999.0
        except urllib.error.URLError:
            pass
        time.sleep(poll_sec)
    raise RuntimeError(f"raw capture {capture_id} did not upload before timeout: {last}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", required=True, help="Directory where the run dir will be created")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument(
        "--skip-prep",
        action="store_true",
        help="Skip prepare_phone_testbed.py (assume the testbed is already up).",
    )
    parser.add_argument(
        "--timeout-sec",
        type=float,
        default=60.0,
        help=(
            "Per-source wait for upload to complete. On the LG H870 dev "
            "client the first AudioRecord buffer for a freshly-built host "
            "can take up to ~30 s to arrive, so the default is generous. "
            "Raise this if the smoke flakes on a slow device."
        ),
    )
    parser.add_argument(
        "--reset-between-sources",
        action="store_true",
        help=(
            "Force-stop and relaunch the phone app between every source. "
            "On the LG H870 dev client, the native AudioRecord for a given "
            "MediaRecorder source only delivers a single short buffer per "
            "host lifetime, so the only way to get a fresh AudioRecord for "
            "each source is a full relaunch. Adds ~10 s per source."
        ),
    )
    parser.add_argument(
        "--disable-between-sources",
        action="store_true",
        help="Disable the mic meter after each source instead of keeping one mounted stream.",
    )
    parser.add_argument(
        "--warmup-sec",
        type=float,
        default=0.5,
        help="Seconds to stream a source before arming raw capture.",
    )
    parser.add_argument(
        "--reset-phone",
        action="store_true",
        help=(
            "Force-stop and relaunch the phone app before the source loop. "
            "Required on devices whose AudioRecord only delivers a single "
            "buffer per host lifetime (e.g. the LG H870 for unprocessed / "
            "default), because re-arming the raw_capture config does not "
            "restart the native host."
        ),
    )
    parser.add_argument(
        "--sources",
        nargs="+",
        default=list(PCM_MIC_SOURCES),
        help=(
            "Override the list of MediaRecorder.AudioSource values to smoke. "
            f"Default: {' '.join(PCM_MIC_SOURCES)}. "
            "Use this to skip a flaky source on a given device (e.g. 'default' "
            "on the LG H870) while keeping the same harness."
        ),
    )
    parser.add_argument("--expected-app-marker", default=EXPECTED_APP_MARKER)
    parser.add_argument("--expected-pcm-js-marker", default=EXPECTED_PCM_MIC_JS_MARKER)
    parser.add_argument("--expected-pcm-native-marker", default=EXPECTED_PCM_MIC_NATIVE_MARKER)
    return parser.parse_args()


def _phone_heartbeat_fresh_and_primed(server_url: str, max_age_sec: float = 5.0) -> bool:
    try:
        status = fetch_phone_heartbeat(server_url, timeout_sec=1.0)
    except Exception:
        return False
    return (
        status.get("screen") == "phone-noise-source"
        and status.get("connection_state") == "connected"
        and bool(status.get("audio_primed"))
        and phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec)
    )


def reset_phone_app(adb: str, server_url: str, *, settle_sec: float = 45.0) -> None:
    """Force-stop + relaunch the phone app, then wait for app readiness.

    On the LG H870 the native `AudioRecord` for a given MediaRecorder source
    only delivers one short buffer per host lifetime. Re-arming the
    `raw_capture` config does not restart the host, so the only reliable
    way to get a fresh `AudioRecord` between sources is to take the app
    down and bring it back up. We do that before the loop so the first
    arm builds a clean `AudioRecord` on the requested source.

    The readiness gate intentionally excludes `mic_meter.ok` because the
    meter is off after a force-stop+relaunch. We block until the app is
    back on the right screen, the SSE/control connection is up, audio is
    primed, and the heartbeat is fresh. The first `arm_capture_for_source`
    will then start the meter and `wait_for_phone_mic_meter_ready` will
    gate the rest of the run on `ok=True`.
    """
    print("[reset] force-stopping phone app", flush=True)
    subprocess.run(
        [adb, "shell", "am", "force-stop", "com.anonymous.phonenoisesource"],
        check=False,
    )
    time.sleep(1.0)
    print("[reset] relaunching phone app", flush=True)
    launch_phone_app(adb)
    deadline = time.time() + settle_sec
    last_status: dict[str, object] | None = None
    while time.time() < deadline:
        try:
            status = fetch_phone_heartbeat(server_url, timeout_sec=1.0)
        except Exception:
            time.sleep(0.5)
            continue
        last_status = status
        if (
            status.get("screen") == "phone-noise-source"
            and status.get("connection_state") == "connected"
            and bool(status.get("audio_primed"))
            and phone_heartbeat_is_fresh(status, max_age_sec=5.0)
        ):
            print("[reset] phone app is ready (screen, connected, primed, fresh heartbeat)", flush=True)
            return
        time.sleep(0.5)
    print(f"[reset] warning: phone app did not become ready within {settle_sec}s: {last_status}", flush=True)


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    run_dir = output_dir / utc_now_iso().replace(":", "").replace("-", "")
    run_dir.mkdir(parents=True, exist_ok=True)

    started_utc = utc_now_iso()
    sources_report: list[dict[str, Any]] = []
    if not args.skip_prep:
        prepare_testbed(
            args.server_url,
            args.mac_output,
            phone_media_volume_steps_from_min=args.phone_media_volume_steps_from_min,
            skip_phone_media_volume_calibration=args.skip_phone_media_volume_calibration,
        )

    adb = find_adb()
    if args.reset_phone and adb:
        reset_phone_app(adb, args.server_url)
    elif args.reset_phone and not adb:
        print("[reset] --reset-phone requested but adb is not on PATH; skipping", flush=True)

    marker_status = wait_for_expected_app_markers(
        args.server_url,
        expected_app_marker=args.expected_app_marker,
        expected_pcm_js_marker=args.expected_pcm_js_marker,
        expected_pcm_native_marker=args.expected_pcm_native_marker,
    )
    print("[smoke] app marker check passed", flush=True)

    try:
        for idx, source in enumerate(args.sources):
            if args.reset_between_sources and adb and idx > 0:
                print(f"[smoke] resetting phone before {source}", flush=True)
                reset_phone_app(adb, args.server_url)
            print(f"[smoke] source={source} warming", flush=True)
            enable_mic_source(args.server_url, source)
            wait_for_phone_mic_meter_ready(args.server_url, timeout_sec=15.0, require_fresh=True)
            if args.warmup_sec > 0:
                time.sleep(float(args.warmup_sec))
            print(f"[smoke] source={source} arming", flush=True)
            armed = arm_capture_for_source(args.server_url, source)
            capture_id = armed["capture_id"]
            capture = wait_for_capture_upload(
                args.server_url,
                capture_id,
                timeout_sec=args.timeout_sec,
            )
            sources_report.append(
                {
                    "source": source,
                    "capture_id": capture_id,
                    "wav_path": capture.get("wav_path"),
                    "metadata_path": capture.get("metadata_path"),
                    "sample_count": capture.get("sample_count"),
                    "target_sample_count": capture.get("target_sample_count"),
                    "label": capture.get("label"),
                    "raw_capture": armed["raw_capture"],
                },
            )
            print(f"[smoke] source={source} uploaded", flush=True)
            if args.disable_between_sources:
                disable_mic_meter(args.server_url)
                time.sleep(5.0)
    finally:
        disable_mic_meter(args.server_url)

    report = {
        "ok": True,
        "started_utc": started_utc,
        "finished_utc": utc_now_iso(),
        "server_url": args.server_url,
        "rms_floor": RMS_FLOOR,
        "capture_sample_rate": CAPTURE_SAMPLE_RATE,
        "capture_duration_sec": CAPTURE_DURATION_SEC,
        "expected_markers": {
            "app_marker": args.expected_app_marker,
            "pcm_mic_js_marker": args.expected_pcm_js_marker,
            "pcm_mic_native_marker": args.expected_pcm_native_marker,
        },
        "observed_markers": app_marker_values(marker_status),
        "sources": sources_report,
    }
    report_path = run_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[smoke] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
