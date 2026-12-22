from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_180hz_replay_family_benchmark.py"

spec = importlib.util.spec_from_file_location("run_lg_180hz_replay_family_benchmark", SCRIPT)
assert spec is not None and spec.loader is not None
bridge = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bridge
spec.loader.exec_module(bridge)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 24, 13, 30, tzinfo=timezone.utc)


def test_main_selects_best_replay_report_and_runs_benchmark(tmp_path: Path, monkeypatch) -> None:
    family_a = tmp_path / "family_a" / "replay_report.json"
    family_b = tmp_path / "family_b" / "replay_report.json"
    for path, score in ((family_a, 17.0), (family_b, 18.0)):
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "run_dir": str(path.parent),
            "selected_durability_matrix_cell": {
                "settings": {
                    "raw_window_sec": 0.2,
                    "min_confidence_db": 3.0,
                    "min_stability_score": 0.25,
                    "complex_gain": 0.5625,
                },
                "durability_score": score,
            },
        }
        path.write_text(json.dumps(payload), encoding="utf-8")

    call_state = {"cmd": None}

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        call_state["cmd"] = cmd
        assert label == "lg-180hz-replay-family-benchmark"

    monkeypatch.setattr(bridge, "run_command", fake_run_command)
    monkeypatch.setattr(bridge, "parse_args", lambda: SimpleNamespace(
        replay_root=[family_a.parent, family_b.parent],
        replay_report=[],
        source_output_device="JBL Flip 5",
        anti_output_device="MacBook Pro Speakers",
        output_dir=str(tmp_path / "out"),
        repeats=5,
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        mac_output="MacBook Pro Speakers",
        mac_output_volume=70,
        candidate_final_hold_relock_rounds=1,
        candidate_final_hold_lock_amplitude_step=0.0025,
        candidate_final_hold_lock_phase_step_deg=2.0,
        candidate_final_hold_predictive_horizon_sec=0.2,
        candidate_final_hold_predictive_amplitude_step=0.004,
        candidate_final_hold_anti_floor=0.018,
        dry_run=False,
    ))

    exit_code = bridge.main()

    assert exit_code == 0
    assert call_state["cmd"] is not None
    cmd = call_state["cmd"]
    assert cmd[cmd.index("--candidate-final-hold-predictive-min-confidence-db") + 1] == "3.0"
    assert cmd[cmd.index("--candidate-final-hold-predictive-complex-gain") + 1] == "0.5625"
    assert cmd[0].endswith("python")


def test_main_can_dry_run_selected_report(tmp_path: Path, monkeypatch) -> None:
    family_a = tmp_path / "family_a" / "replay_report.json"
    family_b = tmp_path / "family_b" / "replay_report.json"
    for path, score in ((family_a, 17.0), (family_b, 18.0)):
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "run_dir": str(path.parent),
            "selected_durability_matrix_cell": {
                "settings": {
                    "raw_window_sec": 0.2,
                    "min_confidence_db": 3.0,
                    "min_stability_score": 0.25,
                    "complex_gain": 0.5625,
                },
                "durability_score": score,
            },
        }
        path.write_text(json.dumps(payload), encoding="utf-8")

    monkeypatch.setattr(bridge, "run_command", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("should not run")))
    monkeypatch.setattr(bridge, "parse_args", lambda: SimpleNamespace(
        replay_root=[family_a.parent, family_b.parent],
        replay_report=[],
        source_output_device="JBL Flip 5",
        anti_output_device="MacBook Pro Speakers",
        output_dir=str(tmp_path / "out"),
        repeats=5,
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        mac_output="MacBook Pro Speakers",
        mac_output_volume=70,
        candidate_final_hold_relock_rounds=1,
        candidate_final_hold_lock_amplitude_step=0.0025,
        candidate_final_hold_lock_phase_step_deg=2.0,
        candidate_final_hold_predictive_horizon_sec=0.2,
        candidate_final_hold_predictive_amplitude_step=0.004,
        candidate_final_hold_anti_floor=0.018,
        dry_run=True,
    ))

    exit_code = bridge.main()

    assert exit_code == 0
