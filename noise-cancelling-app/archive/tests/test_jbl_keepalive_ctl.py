from __future__ import annotations

import importlib.util
import json
from argparse import Namespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "jbl_keepalive_ctl.py"

spec = importlib.util.spec_from_file_location("jbl_keepalive_ctl", SCRIPT)
assert spec is not None and spec.loader is not None
ctl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ctl)


class _FakeProcess:
    def __init__(self, pid: int) -> None:
        self.pid = pid


def test_start_keepalive_writes_pid_and_state(tmp_path: Path, monkeypatch) -> None:
    spawned: dict[str, object] = {}

    def fake_resolve(device_spec: int | str, *, role: str) -> tuple[int, str]:
        assert device_spec == "JBL Flip 6"
        assert role == "keepalive"
        return 3, "JBL Flip 6"

    def fake_popen(cmd, **kwargs):  # noqa: ANN001
        spawned["cmd"] = cmd
        spawned["kwargs"] = kwargs
        return _FakeProcess(4321)

    monkeypatch.setattr(ctl, "resolve_sounddevice_output_device_spec", fake_resolve)
    monkeypatch.setattr(ctl.subprocess, "Popen", fake_popen)

    args = Namespace(
        output_device="JBL Flip 6",
        frequency_hz=180.0,
        amplitude=0.005,
        burst_sec=2.0,
        interval_sec=300.0,
        cycles=12,
        sample_rate=44100,
        state_dir=str(tmp_path),
    )

    assert ctl.start_keepalive(args) == 0

    pid_path = tmp_path / "keepalive.pid"
    report_path = tmp_path / "keepalive_state.json"
    assert pid_path.read_text(encoding="utf-8").strip() == "4321"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["pid"] == 4321
    assert report["output_device_name"] == "JBL Flip 6"
    assert spawned["cmd"][1].endswith("run_jbl_keepalive.py")


def test_stop_keepalive_updates_state(tmp_path: Path, monkeypatch) -> None:
    state_dir = tmp_path
    pid_path = state_dir / "keepalive.pid"
    report_path = state_dir / "keepalive_state.json"
    pid_path.write_text("4321\n", encoding="utf-8")
    report_path.write_text(json.dumps({"status": "running"}), encoding="utf-8")

    monkeypatch.setattr(ctl, "process_alive", lambda pid: True)
    killed: dict[str, object] = {}
    monkeypatch.setattr(ctl.os, "killpg", lambda pid, sig: killed.update({"pid": pid, "sig": sig}))

    args = Namespace(state_dir=str(state_dir))
    assert ctl.stop_keepalive(args) == 0
    assert killed["pid"] == 4321
    updated = json.loads(report_path.read_text(encoding="utf-8"))
    assert updated["status"] == "stopped"
    assert "stopped_utc" in updated
