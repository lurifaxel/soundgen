from __future__ import annotations

from pathlib import Path
import sys
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_gui import PHONE_METRO_PROJECT_URL, build_phone_app_launch_cmd  # noqa: E402


def test_phone_app_launch_cmd_uses_project_url_without_categories() -> None:
    cmd = build_phone_app_launch_cmd("/tmp/adb")

    assert cmd[:5] == ["/tmp/adb", "shell", "am", "start", "-a"]
    assert PHONE_METRO_PROJECT_URL in unquote(cmd[-1])
    assert "index.bundle" not in cmd[-1]
    assert "-c" not in cmd
    assert "android.intent.category.DEFAULT" not in cmd
    assert "android.intent.category.BROWSABLE" not in cmd
