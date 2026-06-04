from __future__ import annotations

from pathlib import Path
import sys
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_gui import PHONE_METRO_PROJECT_URL, build_phone_app_launch_cmd, format_phone_tone_measurement_lines  # noqa: E402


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
