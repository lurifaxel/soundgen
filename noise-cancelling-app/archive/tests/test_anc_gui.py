from __future__ import annotations

from pathlib import Path
import sys
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_gui import (  # noqa: E402
    AncLabApp,
    PHONE_METRO_PROJECT_URL,
    PHONE_SOURCE_AUTHORITY_RUN_DIR,
    PHONE_SOURCE_VISIBILITY_RUN_DIR,
    build_phone_app_launch_cmd,
    build_macos_output_route_cmd,
    build_phone_media_volume_cmd,
    build_phone_source_health_diagnostic_cmd,
    build_phone_source_visibility_cmd,
    collect_experiment_artifacts,
    format_phone_live_monitor_lines,
    format_phone_live_monitor_summary,
    format_phone_source_visibility_report_lines,
    format_phone_tone_measurement_lines,
    estimate_explanation_lines,
    iter_markdown_preview_lines,
    mousewheel_scroll_units,
)


class _Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value) -> None:
        self.value = value


def test_phone_app_launch_cmd_uses_project_url_without_categories() -> None:
    cmd = build_phone_app_launch_cmd("/tmp/adb")

    assert cmd[:5] == ["/tmp/adb", "shell", "am", "start", "-a"]
    launch_url = unquote(cmd[-1])
    assert "exp+phone-noise-source://expo-development-client/?url=" in launch_url
    assert PHONE_METRO_PROJECT_URL.replace("http://", "exp://") in launch_url
    assert "index.bundle" not in cmd[-1]
    assert "-c" not in cmd
    assert "android.intent.category.DEFAULT" not in cmd
    assert "android.intent.category.BROWSABLE" not in cmd


def test_format_phone_tone_measurement_lines_reports_current_run_dbfs() -> None:
    lines = format_phone_tone_measurement_lines(
        {
            "before": {"tone_mag_db": -60.0},
            "during": {"tone_bin_hz": 1000.0, "tone_mag_db": -20.0},
            "before_rms_db": -50.0,
            "during_rms_db": -35.0,
            "tone_mag_delta_db": 40.0,
            "wideband_delta_db": 15.0,
        },
        1000.0,
    )

    assert any("tone_mag=-20.0 dBFS" in line for line in lines)
    assert any("tone_vs_ambient=40.0 dB" in line for line in lines)
    assert any("during_rms=-35.0 dBFS" in line for line in lines)
    assert any("not calibrated SPL" in line for line in lines)
    assert any("Human read:" in line for line in lines)
    assert any("clearly detected" in line for line in lines)


def test_build_phone_source_visibility_cmd_uses_selected_output_device() -> None:
    cmd = build_phone_source_visibility_cmd(
        output_device=12,
        source_frequency_hz=140.0,
        source_amplitude=0.06,
        mac_output_volume=70,
        server_url="http://127.0.0.1:8765",
        warmup_sec=0.5,
        measure_sec=1.5,
        poll_sec=0.25,
        source_sample_rate=44100,
        min_tone_delta_db=6.0,
    )

    assert cmd[0] == sys.executable
    assert cmd[1].endswith("scripts/run_phone_source_visibility.py")
    assert cmd[cmd.index("--source-output-device") + 1] == "12"
    assert cmd[cmd.index("--source-amplitudes") + 1] == "0.06"
    assert cmd[cmd.index("--mac-output-volume") + 1] == "70"
    assert cmd[cmd.index("--output-dir") + 1] == str(PHONE_SOURCE_VISIBILITY_RUN_DIR)


def test_build_phone_media_volume_cmd_uses_requested_steps() -> None:
    cmd = build_phone_media_volume_cmd(server_url="http://127.0.0.1:8765", steps_from_min=12)

    assert cmd[0] == sys.executable
    assert cmd[1].endswith("scripts/set_phone_media_volume.py")
    assert cmd[cmd.index("--server-url") + 1] == "http://127.0.0.1:8765"
    assert cmd[cmd.index("--steps-from-min") + 1] == "12"


def test_build_phone_source_health_diagnostic_cmd_uses_requested_devices() -> None:
    cmd = build_phone_source_health_diagnostic_cmd(
        source_output_device=3,
        anti_output_device=2,
        server_url="http://127.0.0.1:8765",
        health_frequency_hz=140.0,
        source_amplitude=0.06,
        anti_amplitude=0.018,
    )

    assert cmd[0] == sys.executable
    assert cmd[1].endswith("scripts/run_phone_source_authority.py")
    assert cmd[cmd.index("--health-diagnostic")] == "--health-diagnostic"
    assert cmd[cmd.index("--source-output-device") + 1] == "3"
    assert cmd[cmd.index("--anti-output-device") + 1] == "2"
    assert cmd[cmd.index("--health-frequency-hz") + 1] == "140.0"
    assert cmd[cmd.index("--output-dir") + 1] == str(PHONE_SOURCE_AUTHORITY_RUN_DIR)


def test_build_macos_output_route_cmd_targets_requested_device() -> None:
    cmd = build_macos_output_route_cmd("/usr/local/bin/SwitchAudioSource", "JBL Flip 5")

    assert cmd == ["/usr/local/bin/SwitchAudioSource", "-s", "JBL Flip 5"]


def test_format_phone_source_visibility_report_lines_reports_tone_delta() -> None:
    lines = format_phone_source_visibility_report_lines(
        {
            "config": {
                "source_output_device_name": "JBL Flip 5",
                "source_frequency_hz": 140.0,
                "mac_output_volume": 70,
            },
            "results": [
                {
                    "candidate": {"amplitude": 0.06},
                    "source_rms_dbfs": -32.5,
                    "source_tone_mag_dbfs": -24.0,
                    "ambient_rms_dbfs": -40.0,
                    "ambient_tone_mag_dbfs": -30.0,
                    "tone_delta_db": 9.5,
                    "rms_delta_db": 7.25,
                    "visible": True,
                }
            ],
            "visible_amplitudes": [0.06],
        }
    )

    assert lines[0] == "Speaker source probe results:"
    assert any(line.startswith("Name") and "| Value" in line and "| Description" in line for line in lines)
    assert any("Source output device" in line and "JBL Flip 5" in line for line in lines)
    assert any("The selected Mac audio output device" in line for line in lines)
    assert any("Probe frequency (Hz)" in line and "140.0" in line for line in lines)
    assert any("The requested tone frequency" in line for line in lines)
    assert any("Tone volume" in line and "0.060" in line for line in lines)
    assert any("The generated tone amplitude" in line for line in lines)
    assert any("Mac output volume" in line and "70" in line for line in lines)
    assert any("The Mac system output level" in line for line in lines)
    assert any("Phone source RMS (dBFS)" in line and "-32.500" in line for line in lines)
    assert any("Overall phone mic level" in line for line in lines)
    assert any("Phone source tone (dBFS)" in line and "-24.000" in line for line in lines)
    assert any("Target-band tone energy" in line for line in lines)
    assert any("Tone delta (dB)" in line and "9.500" in line for line in lines)
    assert any("Source tone minus ambient tone" in line for line in lines)
    assert any("Tone confidence (dB)" in line for line in lines)
    assert any("Frequency error (Hz)" in line for line in lines)
    assert any("Telemetry fresh" in line for line in lines)
    assert any("Visible" in line and "True" in line for line in lines)
    assert any("crossed the visibility threshold" in line for line in lines)
    assert any("Visible amplitudes" in line and "0.060" in line for line in lines)


def test_format_phone_live_monitor_lines_reports_current_phone_mic_state() -> None:
    lines = format_phone_live_monitor_lines(
        {
            "screen": "phone-noise-source",
            "connection_state": "connected",
            "playing": True,
            "updated_utc": "2026-06-29T12:00:00Z",
            "mic_meter": {
                "ok": True,
                "freshness_ok": True,
                "rms_dbfs": -41.2,
                "peak_dbfs": -17.4,
                "sample_rate": 48000,
                "low_frequency_telemetry": {
                    "frequency_hz": 140.0,
                    "magnitude_dbfs": -31.5,
                    "confidence_db": 9.0,
                    "phase_deg": 180.0,
                },
                "target_tone_telemetry": {
                    "frequency_hz": 140.0,
                    "target_frequency_hz": 140.0,
                    "magnitude_dbfs": -31.0,
                    "confidence_db": 8.5,
                    "phase_deg": 179.0,
                },
                "raw_audio_capture": {
                    "capture_id": "raw_1",
                    "label": "gui_source_140hz",
                    "sample_count": 24000,
                    "target_sample_count": 24000,
                    "uploaded": True,
                    "wav_path": "/tmp/capture.wav",
                },
            },
        }
    )

    assert any("Phone mic monitor" in line for line in lines)
    assert any("rms=-41.2 dBFS" in line for line in lines)
    assert any("low-frequency" in line for line in lines)
    assert any("target-tone" in line for line in lines)
    assert any("raw-capture" in line and "uploaded" in line for line in lines)


def test_format_phone_live_monitor_summary_reports_compact_live_values() -> None:
    summary = format_phone_live_monitor_summary(
        {
            "screen": "phone-noise-source",
            "connection_state": "connected",
            "playing": True,
            "updated_utc": "2026-06-29T12:00:00Z",
            "mic_meter": {
                "ok": True,
                "freshness_ok": True,
                "rms_dbfs": -41.2,
                "peak_dbfs": -17.4,
                "sample_rate": 48000,
                "low_frequency_telemetry": {
                    "frequency_hz": 140.0,
                    "magnitude_dbfs": -31.5,
                    "confidence_db": 9.0,
                    "phase_deg": 180.0,
                },
                "raw_audio_capture": {
                    "capture_id": "raw_1",
                    "sample_count": 24000,
                    "target_sample_count": 24000,
                    "uploaded": True,
                },
            },
        }
    )

    assert summary["heartbeat"].startswith("screen=phone-noise-source")
    assert "connection=connected" in summary["heartbeat"]
    assert "ok=True" in summary["meter"]
    assert "fresh=True" in summary["meter"]
    assert "rms=-41.2 dBFS" in summary["meter"]
    assert "freq=140.0 Hz" in summary["tone"]
    assert "conf=9.0 dB" in summary["tone"]
    assert "id=raw_1" in summary["capture"]
    assert "state=uploaded" in summary["capture"]


def test_finish_phone_live_monitor_poll_updates_current_run_only() -> None:
    scheduled: list[str] = []
    logged: list[str] = []
    fake = type("FakeApp", (), {})()
    fake._phone_live_monitor_active_request = 7
    fake._phone_live_monitor_epoch = 3
    fake.phone_source_probe_live_monitor = _Var(True)
    fake.phone_live_monitor_state = _Var("Stopped.")
    fake.phone_live_monitor_heartbeat = _Var("none")
    fake.phone_live_monitor_meter = _Var("none")
    fake.phone_live_monitor_tone = _Var("none")
    fake.phone_live_monitor_capture = _Var("none")
    fake.phone_source_probe_monitor_status = _Var("Stopped.")
    fake.manual_db_status = _Var("none")
    fake._log = logged.append
    fake._schedule_phone_source_live_monitor = lambda: scheduled.append("scheduled")

    AncLabApp._finish_phone_source_live_monitor_poll(
        fake,
        3,
        7,
        summary={
            "heartbeat": "screen=phone-noise-source",
            "meter": "ok=True fresh=True rms=-40.0 dBFS peak=-20.0 dBFS rate=48000",
            "tone": "freq=140.0 Hz",
            "capture": "none",
        },
        error_message=None,
    )

    assert fake._phone_live_monitor_active_request is None
    assert fake.phone_live_monitor_state.get() == "Running."
    assert fake.phone_live_monitor_meter.get().startswith("ok=True")
    assert fake.manual_db_status.get().startswith("ok=True")
    assert scheduled == ["scheduled"]
    assert logged == []


def test_finish_phone_live_monitor_poll_ignores_stale_worker_result() -> None:
    scheduled: list[str] = []
    logged: list[str] = []
    fake = type("FakeApp", (), {})()
    fake._phone_live_monitor_active_request = None
    fake._phone_live_monitor_epoch = 5
    fake.phone_source_probe_live_monitor = _Var(True)
    fake.phone_live_monitor_state = _Var("Running.")
    fake.phone_live_monitor_heartbeat = _Var("old")
    fake.phone_live_monitor_meter = _Var("old")
    fake.phone_live_monitor_tone = _Var("old")
    fake.phone_live_monitor_capture = _Var("old")
    fake.phone_source_probe_monitor_status = _Var("old")
    fake.manual_db_status = _Var("old")
    fake._log = logged.append
    fake._schedule_phone_source_live_monitor = lambda: scheduled.append("scheduled")

    AncLabApp._finish_phone_source_live_monitor_poll(
        fake,
        4,
        9,
        summary={
            "heartbeat": "new",
            "meter": "new",
            "tone": "new",
            "capture": "new",
        },
        error_message=None,
    )

    assert fake.phone_live_monitor_heartbeat.get() == "old"
    assert fake.phone_live_monitor_meter.get() == "old"
    assert fake.manual_db_status.get() == "old"
    assert scheduled == []
    assert logged == []


def test_collect_experiment_artifacts_includes_referenced_external_paths(tmp_path: Path) -> None:
    experiment = tmp_path / "docs" / "experiments" / "2026-06-30_10-00_demo.md"
    external_run = tmp_path / "runs" / "demo_run" / "report.json"
    external_audio = tmp_path / "runs" / "demo_run" / "capture.wav"
    experiment.parent.mkdir(parents=True, exist_ok=True)
    external_run.parent.mkdir(parents=True, exist_ok=True)
    experiment.write_text(
        "\n".join(
            [
                "# Demo",
                f"Report: [report]({external_run.relative_to(tmp_path)})",
                f"Audio: {external_audio}",
            ]
        ),
        encoding="utf-8",
    )
    external_run.write_text("{}", encoding="utf-8")
    external_audio.write_bytes(b"RIFF")

    artifacts = collect_experiment_artifacts(experiment)

    assert experiment in artifacts
    assert external_run in artifacts
    assert external_audio in artifacts


def test_iter_markdown_preview_lines_marks_headings_and_bullets() -> None:
    lines = iter_markdown_preview_lines("# Title\n\n- item\n```text\ncode\n```\n> quote")

    assert ("Title", "h1") in lines
    assert ("• item", "bullet") in lines
    assert ("code", "code") in lines
    assert ("▌ quote", "quote") in lines


def test_mousewheel_scroll_units_supports_small_trackpad_delta() -> None:
    class Event:
        delta = 1
        num = None

    assert mousewheel_scroll_units(Event()) == -1


def test_mousewheel_scroll_units_supports_linux_buttons() -> None:
    class Event4:
        delta = 0
        num = 4

    class Event5:
        delta = 0
        num = 5

    assert mousewheel_scroll_units(Event4()) == -1
    assert mousewheel_scroll_units(Event5()) == 1


def test_estimate_explanation_lines_scales_with_text_length() -> None:
    short = estimate_explanation_lines("Short note.", 680)
    long = estimate_explanation_lines(
        "This is a longer explanation that should reserve more room so the pane text stays in the same place.",
        680,
    )

    assert short >= 2
    assert long >= short
