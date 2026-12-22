from __future__ import annotations

import importlib.util
import sys
from argparse import Namespace
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_noise_lab_measurement.py"

spec = importlib.util.spec_from_file_location("run_phone_noise_lab_measurement", SCRIPT)
assert spec is not None and spec.loader is not None
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)

preflight_spec = importlib.util.spec_from_file_location("phone_lab_preflight", ROOT / "src" / "phone_lab_preflight.py")
assert preflight_spec is not None and preflight_spec.loader is not None
preflight = importlib.util.module_from_spec(preflight_spec)
sys.modules[preflight_spec.name] = preflight
preflight_spec.loader.exec_module(preflight)


class _FakeProcess:
    def terminate(self) -> None:
        pass

    def wait(self, timeout: float | None = None) -> None:  # noqa: ARG002
        pass

    def kill(self) -> None:
        pass


def _fake_preflight_ok(*args, **kwargs):  # noqa: ANN001, ANN002
    return preflight.PreflightResult(
        ok=True,
        checks=[
            preflight.PreflightCheck("adb available", True, "adb"),
            preflight.PreflightCheck("adb device", True, "device"),
            preflight.PreflightCheck("adb reverse", True, "ok"),
            preflight.PreflightCheck("phone foreground", True, "com.anonymous.phonenoisesource/.MainActivity"),
            preflight.PreflightCheck("phone heartbeat", True, "screen='phone-noise-source', connection_state='connected'"),
        ],
        adb_path="/tmp/adb",
        server_url="http://127.0.0.1:8765",
    )


def test_measurement_runner_writes_expected_artifacts(tmp_path: Path, monkeypatch) -> None:
    sample_rate = 48_000
    pre_sec = 0.05
    tone_sec = 0.05
    post_sec = 0.05
    total_samples = int(round((pre_sec + tone_sec + post_sec) * sample_rate))

    monkeypatch.setattr(
        runner,
        "parse_args",
        lambda: Namespace(
            input_device=1,
            sample_rate=sample_rate,
            frequency_hz=120.0,
            tone_amplitude=0.2,
            pre_tone_sec=pre_sec,
            tone_sec=tone_sec,
            post_tone_sec=post_sec,
            server_host="0.0.0.0",
            server_port=8765,
            output_dir=str(tmp_path),
        ),
    )
    monkeypatch.setattr(runner, "guess_public_base_url", lambda port, host: f"http://192.168.1.42:{port}")
    monkeypatch.setattr(runner, "start_server", lambda *args, **kwargs: _FakeProcess())
    monkeypatch.setattr(runner, "wait_for_health", lambda *args, **kwargs: None)
    monkeypatch.setattr(runner, "run_phone_lab_preflight", _fake_preflight_ok)
    monkeypatch.setattr(runner.time, "sleep", lambda *args, **kwargs: None)
    monkeypatch.setattr(runner.sd, "rec", lambda *args, **kwargs: np.zeros(total_samples, dtype=np.float32).reshape(-1, 1))
    monkeypatch.setattr(runner.sd, "wait", lambda: None)
    monkeypatch.setattr(
        runner,
        "post_json",
        lambda url, payload: {
            "ok": True,
            "command": {
                "command_id": "tone_test",
                "kind": payload["kind"],
                "frequency_hz": payload.get("frequency_hz", 120.0),
                "amplitude": payload.get("amplitude", 0.2),
                "duration_sec": payload.get("duration_sec", tone_sec),
                "sample_rate": payload.get("sample_rate", sample_rate),
                "audio_file": "tone_test.wav",
                "audio_url": "http://192.168.1.42:8765/artifacts/tone_test.wav",
                "created_utc": "2026-05-23T00:00:00Z",
            },
            "state": {},
        },
    )

    def fake_load_jsonl(path: Path) -> list[dict[str, object]]:
        path.write_text(
            '{"revision": 1, "created_utc": "2026-05-23T00:00:00Z", "command": {"command_id": "tone_test", "kind": "play_tone"}}\n',
            encoding="utf-8",
        )
        return [
            {
                "revision": 1,
                "created_utc": "2026-05-23T00:00:00Z",
                "command": {
                    "command_id": "tone_test",
                    "kind": "play_tone",
                },
            }
        ]

    monkeypatch.setattr(runner, "load_jsonl", fake_load_jsonl)

    exit_code = runner.main()
    assert exit_code == 0

    run_dirs = sorted([p for p in tmp_path.iterdir() if p.is_dir()])
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]

    assert (run_dir / "config.json").exists()
    assert (run_dir / "phone_command_log.jsonl").exists()
    assert (run_dir / "mic_recording.wav").exists()
    assert (run_dir / "run_manifest.json").exists()
    assert (run_dir / "report.json").exists()
    assert (run_dir / "phone_noise_lab_summary.svg").exists()


def test_quick_mode_uses_short_timings_by_default() -> None:
    args = Namespace(
        quick=True,
        pre_tone_sec=None,
        tone_sec=None,
        post_tone_sec=None,
    )

    assert runner.resolve_timing(args) == (0.5, 2.0, 0.5)


def test_quick_mode_allows_explicit_timing_overrides() -> None:
    args = Namespace(
        quick=True,
        pre_tone_sec=0.25,
        tone_sec=3.5,
        post_tone_sec=0.25,
    )

    assert runner.resolve_timing(args) == (0.25, 3.5, 0.25)


def test_listen_mode_uses_long_timings_by_default() -> None:
    args = Namespace(
        listen=True,
        pre_tone_sec=None,
        tone_sec=None,
        post_tone_sec=None,
    )

    assert runner.resolve_timing(args) == (1.5, 10.0, 1.5)


def test_listen_mode_allows_explicit_timing_overrides() -> None:
    args = Namespace(
        listen=True,
        pre_tone_sec=1.0,
        tone_sec=12.0,
        post_tone_sec=1.0,
    )

    assert runner.resolve_timing(args) == (1.0, 12.0, 1.0)
