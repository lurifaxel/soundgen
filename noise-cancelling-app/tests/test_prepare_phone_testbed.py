from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from noise_cancelling.ear_session import FOLLOW_SETTLE_SEC
from noise_cancelling.first_run.checks import MAX_LATENCY_SEC
from noise_cancelling.testbed import prepare, services


def test_restart_phone_server_starts_a_fresh_server(tmp_path: Path, monkeypatch) -> None:
    calls: list[tuple[str, object]] = []

    args = SimpleNamespace(
        wifi_phone=False,
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        server_host="0.0.0.0",
        server_port=8765,
        run_dir=str(tmp_path / "run"),
        mac_output="MacBook Pro Speakers",
        mac_output_volume=100,
        adb_reverse_port=8765,
        metro_port=8081,
        route_mac_output=False,
        start_phone_server=True,
        restart_phone_server=True,
        start_phone_metro=False,
        clear_phone_metro_cache=False,
        launch_phone_app=False,
        enable_mic_meter=False,
        phone_media_volume_steps_from_min=None,
        skip_phone_media_volume_calibration=False,
        wait_sec=1.0,
    )

    monkeypatch.setattr(prepare, "parse_args", lambda: args)
    monkeypatch.setattr(prepare, "find_adb", lambda: "/usr/bin/adb")
    monkeypatch.setattr(prepare, "route_macos_output", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "ensure_macos_output_volume", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "adb_reverse", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "wait_for_http_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(prepare, "launch_phone_app", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "wait_for_phone_foreground", lambda *_args, **_kwargs: (True, "ok"))
    monkeypatch.setattr(prepare, "ensure_phone_mic_meter", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "set_phone_media_volume", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "wait_for_phone_app_ready", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "run_setup_preflight", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(
        prepare,
        "stop_processes_on_port",
        lambda port: calls.append(("stop", port)) or {"ok": True, "detail": "stopped", "port": port},
    )
    monkeypatch.setattr(
        prepare,
        "start_phone_server",
        lambda *a, **k: calls.append(("start", k.get("port"))) or SimpleNamespace(pid=4321),
    )
    monkeypatch.setattr(prepare, "_write_json", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(prepare, "_write_latest_pointer", lambda *_args, **_kwargs: None)

    assert prepare.main() == 0

    assert ("stop", 8765) in calls
    assert any(step == "start" for step, _payload in calls)


def test_clear_phone_metro_cache_restarts_healthy_metro(tmp_path: Path, monkeypatch) -> None:
    calls: list[tuple[str, object]] = []

    args = SimpleNamespace(
        wifi_phone=False,
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        server_host="0.0.0.0",
        server_port=8765,
        run_dir=str(tmp_path / "run"),
        mac_output="MacBook Pro Speakers",
        mac_output_volume=100,
        adb_reverse_port=8765,
        metro_port=8081,
        route_mac_output=False,
        start_phone_server=False,
        restart_phone_server=False,
        start_phone_metro=True,
        clear_phone_metro_cache=True,
        launch_phone_app=False,
        enable_mic_meter=False,
        phone_media_volume_steps_from_min=None,
        skip_phone_media_volume_calibration=False,
        wait_sec=1.0,
    )

    monkeypatch.setattr(prepare, "parse_args", lambda: args)
    monkeypatch.setattr(prepare, "find_adb", lambda: "/usr/bin/adb")
    monkeypatch.setattr(prepare, "adb_reverse", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "is_phone_metro_healthy", lambda: True)
    monkeypatch.setattr(prepare, "wait_for_http_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(prepare, "set_phone_media_volume", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "run_setup_preflight", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(
        prepare,
        "stop_processes_on_port",
        lambda port: calls.append(("stop", port)) or {"ok": True, "detail": "stopped", "port": port},
    )
    monkeypatch.setattr(
        prepare,
        "start_phone_metro",
        lambda *a, **k: calls.append(("metro", k.get("clear_cache"))) or SimpleNamespace(pid=9876),
    )
    monkeypatch.setattr(prepare, "_write_json", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(prepare, "_write_latest_pointer", lambda *_args, **_kwargs: None)

    assert prepare.main() == 0

    assert ("stop", 8081) in calls
    assert ("metro", True) in calls


def test_phone_media_volume_calibration_runs_after_phone_ready(tmp_path: Path, monkeypatch) -> None:
    calls: list[tuple[str, object]] = []

    args = SimpleNamespace(
        wifi_phone=False,
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        server_host="0.0.0.0",
        server_port=8765,
        run_dir=str(tmp_path / "run"),
        mac_output="MacBook Pro Speakers",
        mac_output_volume=100,
        adb_reverse_port=8765,
        metro_port=8081,
        route_mac_output=False,
        start_phone_server=False,
        restart_phone_server=False,
        start_phone_metro=False,
        clear_phone_metro_cache=False,
        launch_phone_app=False,
        enable_mic_meter=True,
        phone_media_volume_steps_from_min=10,
        skip_phone_media_volume_calibration=False,
        wait_sec=1.0,
    )

    monkeypatch.setattr(prepare, "parse_args", lambda: args)
    monkeypatch.setattr(prepare, "find_adb", lambda: "/usr/bin/adb")
    monkeypatch.setattr(prepare, "adb_reverse", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "ensure_phone_mic_meter", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "wait_for_phone_app_ready", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "run_setup_preflight", lambda *_args, **_kwargs: {"ok": True})
    monkeypatch.setattr(prepare, "set_phone_media_volume", lambda *a, **k: calls.append(("media", (a, k))) or {"ok": True})
    monkeypatch.setattr(prepare, "_write_json", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(prepare, "_write_latest_pointer", lambda *_args, **_kwargs: None)

    assert prepare.main() == 0

    assert calls
    label, payload = calls[0]
    assert label == "media"
    assert payload[1]["steps_from_min"] == 10


@pytest.mark.parametrize(("run_dir", "here"), [("runs/a", True), ("runs/gone", False)])
def test_a_server_from_another_copy_of_the_code_is_noticed(tmp_path: Path, monkeypatch, run_dir, here) -> None:
    (tmp_path / "runs" / "a").mkdir(parents=True)
    answer = json.dumps({"run_dir_path": run_dir}).encode()
    monkeypatch.setattr(services, "APP_ROOT", tmp_path)
    monkeypatch.setattr(services.urllib.request, "urlopen", lambda *_a, **_k: io.BytesIO(answer))
    assert services.server_saves_here("http://127.0.0.1:8765") is here


def test_a_server_in_another_folder_is_not_ours(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "old").mkdir()
    (tmp_path / "new").mkdir()
    answer = json.dumps({"run_dir_path": str(tmp_path / "old")}).encode()
    monkeypatch.setattr(services, "APP_ROOT", tmp_path / "new")
    monkeypatch.setattr(services.urllib.request, "urlopen", lambda *_a, **_k: io.BytesIO(answer))
    assert not services.server_saves_here("http://127.0.0.1:8765")


def test_the_delay_limit_fits_within_the_followers_wait() -> None:
    assert MAX_LATENCY_SEC < FOLLOW_SETTLE_SEC


@pytest.mark.parametrize(("marker", "streaming", "expected"), [
    ("phone-web-page", True, 0),
    ("phone-web-page", False, 1),
    ("native-app", True, 1),
])
def test_wifi_setup_requires_a_streaming_browser(tmp_path, monkeypatch, marker, streaming, expected) -> None:
    monkeypatch.setattr("sys.argv", [
        "prepare_phone_testbed.py", "--wifi-phone", "--mac-output-volume", "40", "--run-dir", str(tmp_path),
    ])
    monkeypatch.setattr(prepare, "wait_for_phone_app_ready", lambda *args, **kwargs: {
        "app_marker": marker, "mic_meter": {"is_streaming": streaming},
    })
    monkeypatch.setattr(prepare, "route_macos_output", lambda name: {"ok": True, "current_output": name})
    monkeypatch.setattr(prepare, "ensure_macos_output_volume", lambda volume: {"ok": True, "current_volume": volume})
    monkeypatch.setattr(prepare, "find_adb", lambda: pytest.fail("Wi-Fi setup must not use ADB"))

    assert prepare.main() == expected
    (report,) = tmp_path.glob("*/setup_report.json")
    assert json.loads(report.read_text())["ok"] is (expected == 0)
