from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TESTS = ROOT / "tests"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(TESTS))

from optimize_sim import (  # noqa: E402
    build_baseline_configs,
    build_quick_probe_scenarios,
    choose_fallback_action,
    limit_scenarios,
    spread_sample,
    should_refine,
    summarize_reductions,
)


def test_summarize_reductions_reports_robust_metrics() -> None:
    summary = summarize_reductions([4.0, 2.0, -1.0, 3.0])
    assert summary["mean_reduction_db"] == 2.0
    assert summary["median_reduction_db"] == 2.5
    assert summary["worst_case_reduction_db"] == -1.0
    assert "robust_score" in summary


def test_should_refine_requires_positive_validation() -> None:
    good_state = {
        "search_mode": "coarse",
        "passed_thresholds": True,
        "validation_metrics": {
            "robust_score": 1.0,
            "worst_case_reduction_db": 0.5,
        },
    }
    bad_state = {
        "search_mode": "coarse",
        "passed_thresholds": False,
        "validation_metrics": {
            "robust_score": 1.0,
            "worst_case_reduction_db": -0.5,
        },
    }
    assert should_refine(good_state) is True
    assert should_refine(bad_state) is False


def test_choose_fallback_action_switches_masking_for_do_not_worsen() -> None:
    action = choose_fallback_action(
        {"expected_regime": "do_not_worsen", "fallback_mode": "masking"},
        {"experience_mic_reduction_db": 12.0, "speaker_output_saturation_ratio": 0.0},
    )
    assert action == "switch_to_masking"


def test_baseline_configs_include_frozen_controls() -> None:
    baselines = build_baseline_configs(None)
    assert baselines["no_cancellation"].controller_mode == "off"
    assert baselines["fixed_anti_phase_tone"].controller_mode == "tone"
    assert baselines["masking_only_fallback"].tone_hz == 1800.0


def test_limit_scenarios_keeps_quick_screening_small() -> None:
    scenarios = [{"seed": 1}, {"seed": 2}, {"seed": 3}]
    screened = limit_scenarios(scenarios, 2)
    assert screened == [{"seed": 1}, {"seed": 2}]


def test_spread_sample_covers_grid_edges() -> None:
    items = [0, 1, 2, 3, 4]

    assert spread_sample(items, 2) == [0, 4]
    assert spread_sample(items, 3) == [0, 2, 4]


def test_build_quick_probe_scenarios_includes_phone_like_validation() -> None:
    scenario_sets = {
        "train": [{"id": "train-a"}, {"id": "train-b"}],
        "phone_validation": [{"id": "phone-a"}, {"id": "phone-b"}],
        "no_signal": [{"id": "no-signal-a"}],
        "validation": [{"id": "validation-a"}],
    }

    probe = build_quick_probe_scenarios(scenario_sets, 1)

    assert probe == [{"id": "train-a"}, {"id": "phone-a"}, {"id": "no-signal-a"}]
