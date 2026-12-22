from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_hold_margin_sweep.py"

spec = importlib.util.spec_from_file_location("run_lg_default_hold_margin_sweep", SCRIPT)
assert spec is not None and spec.loader is not None
sweep = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = sweep
spec.loader.exec_module(sweep)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 18, 12, 15, tzinfo=timezone.utc)


def _summary_for_cmd(cmd: list[str]) -> dict[str, object]:
    if "--candidate-final-hold-predictive-track" not in cmd:
        delta = -0.2
    else:
        horizon = float(cmd[cmd.index("--candidate-final-hold-predictive-horizon-sec") + 1])
        amp = float(cmd[cmd.index("--candidate-final-hold-predictive-amplitude-step") + 1])
        confidence = float(cmd[cmd.index("--candidate-final-hold-predictive-min-confidence-db") + 1])
        if horizon == 0.05 and amp == 0.0015 and confidence == 8.0:
            delta = 0.8
        elif horizon == 0.15 and amp == 0.003 and confidence == 1.5:
            delta = 0.5
        elif horizon == 0.1 and amp == 0.0025 and confidence == 4.5:
            delta = 0.2
        else:
            delta = -0.1
    canonical = 0.1
    candidate = canonical + delta
    return {
        "candidate_minus_canonical_final_hold_reduction_mean_db": {"mean": delta, "min": delta, "max": delta, "std": 0.0},
        "candidate_final_hold_reduction_mean_db": {"mean": candidate, "min": candidate, "max": candidate, "std": 0.0},
        "canonical_final_hold_reduction_mean_db": {"mean": canonical, "min": canonical, "max": canonical, "std": 0.0},
        "passes_benchmark": delta > 0.0,
        "passes_stronger_target": delta >= 1.0,
    }


def test_sweep_selects_best_candidate_and_confirms_it(tmp_path: Path, monkeypatch) -> None:
    output_root = tmp_path / "runs"
    calls: list[str] = []

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        calls.append(label)
        output_dir = Path(cmd[cmd.index("--output-dir") + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = output_dir / f"20260618-1215{len(calls):02d}_lg_default_hold_margin_benchmark"
        run_dir.mkdir(parents=True, exist_ok=True)
        summary = _summary_for_cmd(cmd)
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        (run_dir / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    monkeypatch.setattr(sweep, "run_command", fake_run_command)
    monkeypatch.setattr(sweep, "datetime", _FixedDatetime)
    monkeypatch.setattr(
        sweep,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 5",
            anti_output_device="MacBook Pro Speakers",
            output_dir=str(output_root),
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=70,
            sweep_repeats=1,
            confirm_repeats=3,
        ),
    )

    exit_code = sweep.main()
    sweep_dir = output_root / "20260618-121500_lg_default_hold_margin_sweep"
    summary = json.loads((sweep_dir / "summary.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert len(calls) == 6
    assert summary["trial_count"] == 5
    assert summary["best_trial_name"] == "predictive-tight"
    assert summary["confirmation"]["passes_benchmark"] is True
    assert summary["passes_benchmark"] is True
