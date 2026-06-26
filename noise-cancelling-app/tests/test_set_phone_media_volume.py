from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "set_phone_media_volume.py"

spec = importlib.util.spec_from_file_location("set_phone_media_volume", SCRIPT)
assert spec is not None and spec.loader is not None
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def test_helper_exits_zero_on_success(monkeypatch) -> None:
    monkeypatch.setattr(helper, "parse_args", lambda: SimpleNamespace(server_url="http://127.0.0.1:8765", steps_from_min=10, settle_ms=100, timeout_sec=1.0, poll_sec=0.1))
    monkeypatch.setattr(helper, "wait_for_http_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(
        helper,
        "set_phone_media_volume",
        lambda *_args, **_kwargs: {"ok": True, "target_volume": 10, "final_volume": 10},
    )

    assert helper.main() == 0


def test_helper_exits_nonzero_on_mismatched_final_volume(monkeypatch) -> None:
    monkeypatch.setattr(helper, "parse_args", lambda: SimpleNamespace(server_url="http://127.0.0.1:8765", steps_from_min=10, settle_ms=100, timeout_sec=1.0, poll_sec=0.1))
    monkeypatch.setattr(helper, "wait_for_http_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(
        helper,
        "set_phone_media_volume",
        lambda *_args, **_kwargs: {"ok": True, "target_volume": 10, "final_volume": 9},
    )

    assert helper.main() == 1
