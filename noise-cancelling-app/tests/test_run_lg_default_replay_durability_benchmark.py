from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_replay_durability_benchmark.py"

spec = importlib.util.spec_from_file_location("run_lg_default_replay_durability_benchmark", SCRIPT)
assert spec is not None and spec.loader is not None
bridge = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bridge
spec.loader.exec_module(bridge)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 23, 9, 10, tzinfo=timezone.utc)


def test_main_runs_benchmark_with_replay_selected_settings(tmp_path: Path, monkeypatch) -> None:
    replay_report_path = tmp_path / "replay_report.json"
    replay_report_path.write_text(
        json.dumps(
            {
                "selected_durability_matrix_cell": {
                    "settings": {
                        "raw_window_sec": 0.2,
                        "min_confidence_db": 1.0,
                        "min_stability_score": 0.0,
                        "complex_gain": 0.5625,
                    }
                }
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    call_state = {"cmd": None}

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        call_state["cmd"] = cmd
        assert label == "lg-default-replay-durability-benchmark"

    monkeypatch.setattr(bridge, "run_command", fake_run_command)
    monkeypatch.setattr(bridge, "datetime", _FixedDatetime)
    monkeypatch.setattr(
        bridge,
        "parse_args",
        lambda: SimpleNamespace(
            replay_report=str(replay_report_path),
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
        ),
    )

    exit_code = bridge.main()

    assert exit_code == 0
    assert call_state["cmd"] is not None
    cmd = call_state["cmd"]
    assert cmd[cmd.index("--repeats") + 1] == "5"
    assert cmd[cmd.index("--candidate-final-hold-relock-rounds") + 1] == "1"
    assert cmd[cmd.index("--candidate-final-hold-predictive-min-confidence-db") + 1] == "1.0"
    assert cmd[cmd.index("--candidate-final-hold-predictive-min-stability-score") + 1] == "0.0"
    assert cmd[cmd.index("--candidate-final-hold-predictive-complex-gain") + 1] == "0.5625"
