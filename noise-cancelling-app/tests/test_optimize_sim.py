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
    build_grid,
    build_quick_probe_scenarios,
    choose_fallback_action,
    candidate_sort_key,
    limit_scenarios,
    evaluate_controller,
    SimConfig,
    _SIMULATION_CACHE,
    quick_shortlist,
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


def test_build_grid_includes_lower_output_limits_in_adaptive_mode() -> None:
    grid, mode = build_grid(
        {
            "filter_len": 96,
            "step_size": 0.03,
            "leak": 1e-5,
            "output_limit": 0.7,
        }
    )

    assert mode == "adaptive"
    assert grid["output_limit"] == [0.25, 0.5, 0.7]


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

    probe = build_quick_probe_scenarios(scenario_sets)

    assert probe == [{"id": "train-a"}, {"id": "train-b"}, {"id": "phone-a"}, {"id": "phone-b"}, {"id": "no-signal-a"}]


def test_candidate_sort_key_prefers_source_only_delta_before_saturation() -> None:
    lower_source_only_delta = {
        "passed_thresholds": True,
        "baseline_comparisons": {
            "no_cancellation": {
                "phone_experience_worst_case_delta": 1.0,
                "validation_robust_score_delta": 1.0,
            }
        },
        "validation_metrics": {
            "worst_case_reduction_db": 1.5,
            "robust_score": 1.0,
        },
        "phone_validation_metrics": {
            "experience_mic_worst_case_reduction_db": 1.0,
            "robust_score": 1.0,
            "speaker_output_saturation_ratio_worst": 0.0,
        },
        "metrics": {"robust_score": 1.0},
    }
    higher_source_only_delta = {
        "passed_thresholds": True,
        "baseline_comparisons": {
            "no_cancellation": {
                "phone_experience_worst_case_delta": 2.0,
                "validation_robust_score_delta": 2.0,
            }
        },
        "validation_metrics": {
            "worst_case_reduction_db": 2.5,
            "robust_score": 3.0,
        },
        "phone_validation_metrics": {
            "experience_mic_worst_case_reduction_db": 2.0,
            "robust_score": 3.0,
            "speaker_output_saturation_ratio_worst": 0.12,
        },
        "metrics": {"robust_score": 3.0},
    }

    assert candidate_sort_key(lower_source_only_delta) < candidate_sort_key(higher_source_only_delta)


def test_candidate_sort_key_prefers_source_only_delta_before_robustness() -> None:
    weaker_source_only = {
        "passed_thresholds": True,
        "baseline_comparisons": {
            "no_cancellation": {
                "phone_experience_worst_case_delta": 0.5,
                "validation_robust_score_delta": 0.5,
            }
        },
        "validation_metrics": {
            "worst_case_reduction_db": 2.0,
            "robust_score": 4.0,
        },
        "phone_validation_metrics": {
            "experience_mic_worst_case_reduction_db": 2.0,
            "robust_score": 4.0,
            "speaker_output_saturation_ratio_worst": 0.01,
        },
        "metrics": {"robust_score": 4.0},
    }
    stronger_source_only = {
        "passed_thresholds": True,
        "baseline_comparisons": {
            "no_cancellation": {
                "phone_experience_worst_case_delta": 1.5,
                "validation_robust_score_delta": 1.5,
            }
        },
        "validation_metrics": {
            "worst_case_reduction_db": 1.8,
            "robust_score": 2.0,
        },
        "phone_validation_metrics": {
            "experience_mic_worst_case_reduction_db": 1.8,
            "robust_score": 2.0,
            "speaker_output_saturation_ratio_worst": 0.01,
        },
        "metrics": {"robust_score": 2.0},
    }

    assert candidate_sort_key(weaker_source_only) < candidate_sort_key(stronger_source_only)


def test_quick_shortlist_prefers_passing_candidates() -> None:
    screening_trials = [
        {"screening_metrics": {"passed_thresholds": False}, "config": {"id": "fail-1"}},
        {"screening_metrics": {"passed_thresholds": True}, "config": {"id": "pass-1"}},
        {"screening_metrics": {"passed_thresholds": False}, "config": {"id": "fail-2"}},
    ]

    shortlisted = quick_shortlist(screening_trials, 2)

    assert shortlisted == [{"screening_metrics": {"passed_thresholds": True}, "config": {"id": "pass-1"}}]


def test_quick_shortlist_prefers_low_saturation_passing_candidates() -> None:
    screening_trials = [
        {
            "screening_metrics": {
                "passed_thresholds": True,
                "speaker_output_saturation_ratio_worst": 0.12,
            },
            "config": {"id": "pass-hot"},
        },
        {
            "screening_metrics": {
                "passed_thresholds": True,
                "speaker_output_saturation_ratio_worst": 0.01,
            },
            "config": {"id": "pass-cool"},
        },
    ]

    shortlisted = quick_shortlist(screening_trials, 1)

    assert shortlisted == [{"screening_metrics": {"passed_thresholds": True, "speaker_output_saturation_ratio_worst": 0.01}, "config": {"id": "pass-cool"}}]


def test_quick_shortlist_uses_single_fallback_when_nothing_passes() -> None:
    screening_trials = [
        {"screening_metrics": {"passed_thresholds": False}, "config": {"id": "fail-1"}},
        {"screening_metrics": {"passed_thresholds": False}, "config": {"id": "fail-2"}},
    ]

    shortlisted = quick_shortlist(screening_trials, 5)

    assert shortlisted == [{"screening_metrics": {"passed_thresholds": False}, "config": {"id": "fail-1"}}]


def test_evaluate_controller_reuses_simulation_cache(monkeypatch) -> None:
    calls: list[SimConfig] = []

    def fake_simulate(cfg: SimConfig) -> dict:
        calls.append(cfg)
        return {
            "config": cfg.__dict__,
            "metrics": {
                "estimated_reduction_db": 1.5,
                "control_mic_reduction_db": 1.5,
                "control_tail_rms_db": -120.0,
                "control_tail_decay_db": 0.0,
                "speaker_output_saturation_ratio": 0.0,
                "speaker_clipping_count": 0,
            },
        }

    monkeypatch.setattr("optimize_sim.simulate_nlms_anc", fake_simulate)
    _SIMULATION_CACHE.clear()
    cfg = SimConfig(duration_sec=2.0, filter_len=16, step_size=0.01, leak=1e-5, output_limit=0.5)
    scenarios = [
        {"seed": 1, "noise_mode": "white", "blend": 0.25, "primary_path_delay_samples": 0, "secondary_path_taps": 1, "secondary_decay": 0.88},
        {"seed": 1, "noise_mode": "white", "blend": 0.25, "primary_path_delay_samples": 0, "secondary_path_taps": 1, "secondary_decay": 0.88},
    ]

    evaluate_controller(cfg, scenarios)

    assert len(calls) == 1
