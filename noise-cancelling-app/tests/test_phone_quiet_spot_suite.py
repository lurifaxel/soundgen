from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_suite.py"

spec = importlib.util.spec_from_file_location("run_phone_quiet_spot_suite", SCRIPT)
assert spec is not None and spec.loader is not None
suite = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = suite
spec.loader.exec_module(suite)


def _args() -> SimpleNamespace:
    return SimpleNamespace(
        source_output_device=3,
        anti_output_device=2,
        server_url="http://127.0.0.1:8765",
        source_amplitude=0.16,
        source_sample_rate=44100,
        anti_sample_rate=48000,
        search_frequencies_hz="auto",
        search_amplitudes="0.03,0.06",
        search_phases_deg="0,180",
        search_mode="adaptive",
        adaptive_rounds=1,
        adaptive_frequency_step_hz=10.0,
        adaptive_amplitude_step=0.03,
        adaptive_phase_step_deg=45.0,
        adaptive_step_decay=0.5,
        min_search_frequency_hz=40.0,
        max_search_frequency_hz=260.0,
        min_search_amplitude=0.0,
        max_search_amplitude=0.18,
        source_warmup_sec=5.0,
        settle_sec=0.8,
        score_sec=1.2,
        baseline_sec=2.0,
        final_hold_sec=10.0,
        final_control_sec=10.0,
        target_reduction_db=10.0,
        required_success_sec=10.0,
        max_instant_worsening_db=1.0,
        max_peak_dbfs=-3.0,
        poll_sec=0.25,
    )


def test_build_trial_command_uses_fixture_frequency_but_auto_search(tmp_path: Path) -> None:
    cmd = suite.build_trial_command(_args(), frequency_hz=140.0, output_dir=tmp_path)

    assert "--source-frequency-hz" in cmd
    assert cmd[cmd.index("--source-frequency-hz") + 1] == "140.0"
    assert "--initial-anti-frequency-hz" in cmd
    assert cmd[cmd.index("--initial-anti-frequency-hz") + 1] == "140.0"
    assert "--search-frequencies-hz" in cmd
    assert cmd[cmd.index("--search-frequencies-hz") + 1] == "auto"
    assert "--interleave-control" in cmd
    assert cmd[cmd.index("--final-hold-sec") + 1] == "10.0"
    assert cmd[cmd.index("--final-control-sec") + 1] == "10.0"


def test_summarize_suite_requires_all_trials_pass() -> None:
    summary = suite.summarize_suite([
        {"frequency_hz": 80.0, "ok": True},
        {"frequency_hz": 140.0, "ok": False},
    ])

    assert summary["trial_count"] == 2
    assert summary["passed_count"] == 1
    assert summary["all_passed"] is False


def test_summarize_report_extracts_success_gate(tmp_path: Path) -> None:
    report = {
        "success_gate": {"ok": True, "failed_checks": []},
        "final_score": {"reduction_db": 11.0},
        "best_score": {"reduction_db": 12.0, "candidate": {"frequency_hz": 140.0}},
    }

    summary = suite.summarize_report(140.0, tmp_path, report)

    assert summary["ok"] is True
    assert summary["final_reduction_db"] == 11.0
    assert summary["best_reduction_db"] == 12.0
    assert summary["best_candidate"] == {"frequency_hz": 140.0}
