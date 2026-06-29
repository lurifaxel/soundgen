from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

import phone_lab_preflight as preflight  # noqa: E402


def test_phone_lab_preflight_rejects_wrong_screen(monkeypatch) -> None:
    monkeypatch.setattr(preflight, "find_adb", lambda: "/tmp/adb")
    monkeypatch.setattr(preflight, "_read_adb_devices", lambda adb: (True, "device"))  # noqa: ARG005
    monkeypatch.setattr(preflight, "ensure_adb_reverse", lambda port: preflight.PreflightCheck("adb reverse", True, "ok"))  # noqa: ARG005
    monkeypatch.setattr(preflight, "_read_phone_foreground", lambda adb: (False, "DevLauncherActivity"))  # noqa: ARG005
    monkeypatch.setattr(
        preflight,
        "_read_phone_heartbeat",
        lambda server_url: (
            True,
            "screen='phone-noise-source', connection_state='connected', updated_utc='2026-06-05T08:37:10Z'",
            {"screen": "phone-noise-source", "updated_utc": "2026-06-05T08:37:10Z"},
        ),
    )  # noqa: ARG005,E501
    monkeypatch.setattr(preflight, "phone_heartbeat_is_fresh", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(preflight, "phone_mic_meter_is_fresh", lambda status: True)  # noqa: ARG005

    result = preflight.run_phone_lab_preflight(server_url="http://127.0.0.1:8765")

    assert result.ok is False
    assert any(check.name == "phone foreground" and check.ok is False for check in result.checks)


def test_phone_lab_preflight_rejects_launcher_even_when_main_activity_is_present(monkeypatch) -> None:
    monkeypatch.setattr(
        preflight,
        "_run_capture",
        lambda cmd: SimpleNamespace(  # noqa: ARG005
            stdout=(
                "mFocusedApp=Token{... com.anonymous.phonenoisesource/expo.modules.devlauncher.launcher.DevLauncherActivity}\n"
                "mCurrentFocus=Window{... com.anonymous.phonenoisesource/expo.modules.devlauncher.launcher.DevLauncherActivity}\n"
                "mFocusedApp=AppWindowToken{... com.anonymous.phonenoisesource/.MainActivity}\n"
            )
        ),
    )

    ok, detail = preflight._read_phone_foreground("/tmp/adb")

    assert ok is False
    assert "DevLauncherActivity" in detail


def test_phone_lab_preflight_accepts_expected_screen(monkeypatch) -> None:
    monkeypatch.setattr(preflight, "find_adb", lambda: "/tmp/adb")
    monkeypatch.setattr(preflight, "_read_adb_devices", lambda adb: (True, "device"))  # noqa: ARG005
    monkeypatch.setattr(preflight, "ensure_adb_reverse", lambda port: preflight.PreflightCheck("adb reverse", True, "ok"))  # noqa: ARG005
    monkeypatch.setattr(
        preflight,
        "_read_phone_foreground",
        lambda adb: (True, "mCurrentFocus=Window{... com.anonymous.phonenoisesource/.MainActivity}"),  # noqa: ARG005
    )
    monkeypatch.setattr(
        preflight,
        "_read_phone_heartbeat",
        lambda server_url: (
            True,
            "screen='phone-noise-source', connection_state='connected', updated_utc='2026-06-05T08:37:10Z'",
            {"screen": "phone-noise-source", "updated_utc": "2026-06-05T08:37:10Z"},
        ),
    )  # noqa: ARG005,E501
    monkeypatch.setattr(preflight, "phone_heartbeat_is_fresh", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(preflight, "phone_mic_meter_is_fresh", lambda status: True)  # noqa: ARG005

    result = preflight.run_phone_lab_preflight(server_url="http://127.0.0.1:8765")

    assert result.ok is True
    assert all(check.ok for check in result.checks)


def test_phone_lab_preflight_rejects_stale_heartbeat(monkeypatch) -> None:
    monkeypatch.setattr(preflight, "find_adb", lambda: "/tmp/adb")
    monkeypatch.setattr(preflight, "_read_adb_devices", lambda adb: (True, "device"))  # noqa: ARG005
    monkeypatch.setattr(preflight, "ensure_adb_reverse", lambda port: preflight.PreflightCheck("adb reverse", True, "ok"))  # noqa: ARG005
    monkeypatch.setattr(
        preflight,
        "_read_phone_foreground",
        lambda adb: (True, "mCurrentFocus=Window{... com.anonymous.phonenoisesource/.MainActivity}"),  # noqa: ARG005
    )
    monkeypatch.setattr(
        preflight,
        "_read_phone_heartbeat",
        lambda server_url: (
            True,
            "screen='phone-noise-source', connection_state='connected', updated_utc='2026-06-05T08:30:00Z'",
            {"screen": "phone-noise-source", "updated_utc": "2026-06-05T08:30:00Z"},
        ),
    )  # noqa: ARG005,E501
    monkeypatch.setattr(preflight, "phone_heartbeat_is_fresh", lambda status: False)  # noqa: ARG005
    monkeypatch.setattr(preflight, "phone_mic_meter_is_fresh", lambda status: False)  # noqa: ARG005

    result = preflight.run_phone_lab_preflight(server_url="http://127.0.0.1:8765")

    assert result.ok is False
    assert any(check.name == "phone heartbeat fresh" and check.ok is False for check in result.checks)
