from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_speaker_sanity_check.py"

sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("run_phone_speaker_sanity_check", SCRIPT)
assert spec is not None and spec.loader is not None
speaker_sanity = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = speaker_sanity
spec.loader.exec_module(speaker_sanity)


def test_select_confirmation_amplitude_prefers_smallest_visible() -> None:
    amplitude, reason = speaker_sanity.select_confirmation_amplitude(
        {
            "visible_amplitudes": [0.12, 0.06],
            "results": [],
        },
        fallback_amplitudes=[0.04, 0.06, 0.12],
    )

    assert amplitude == 0.06
    assert reason == "min_visible_amplitude"


def test_select_confirmation_amplitude_falls_back_to_max_tested() -> None:
    amplitude, reason = speaker_sanity.select_confirmation_amplitude(
        {
            "visible_amplitudes": [],
            "results": [
                {"visible": False, "candidate": {"amplitude": 0.04}},
                {"visible": False, "candidate": {"amplitude": 0.06}},
            ],
        },
        fallback_amplitudes=[0.04, 0.06, 0.18],
    )

    assert amplitude == 0.18
    assert reason == "max_tested_fallback_amplitude"


def test_build_verdict_requires_visibility_and_raw_delta() -> None:
    verdict = speaker_sanity.build_verdict(
        visibility_report={
            "visible_amplitudes": [],
            "results": [
                {"tone_delta_db": 0.0},
                {"tone_delta_db": 0.0},
            ],
        },
        ambient_raw_score={"tone_mag_dbfs": -40.0, "wideband_rms_dbfs": -42.0},
        source_raw_score={"tone_mag_dbfs": -40.0, "wideband_rms_dbfs": -35.0},
        min_visibility_delta_db=6.0,
        min_raw_tone_delta_db=6.0,
    )

    assert verdict["ok"] is False
    assert verdict["visibility_ok"] is False
    assert verdict["raw_ok"] is False
    assert "visibility_contains_exact_zero" in verdict["suspicious_patterns"]
    assert "visibility_repeated_rounded_value" in verdict["suspicious_patterns"]
    assert "raw_tone_delta_exact_zero" in verdict["suspicious_patterns"]
