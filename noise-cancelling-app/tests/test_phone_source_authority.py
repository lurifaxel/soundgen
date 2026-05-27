from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"

sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("run_phone_source_authority", SCRIPT)
assert spec is not None and spec.loader is not None
authority = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = authority
spec.loader.exec_module(authority)


def _score(rms: float, amplitude: float = 0.0) -> dict:
    return {
        "rms_mean_dbfs": rms,
        "candidate": {
            "frequency_hz": 80.0,
            "amplitude": amplitude,
            "phase_deg": 0.0,
        },
    }


def test_summarize_frequency_detects_enough_anti_authority() -> None:
    summary = authority.summarize_frequency(
        frequency_hz=80.0,
        ambient_score=_score(-60.0),
        source_score=_score(-30.0),
        anti_scores=[_score(-38.0, 0.09), _score(-34.0, 0.18)],
        allowed_anti_deficit_db=6.0,
    )

    assert summary["source_vs_ambient_db"] == 30.0
    assert summary["anti_vs_source_db"] == -4.0
    assert summary["best_anti_amplitude"] == 0.18
    assert summary["has_authority"] is True


def test_summarize_frequency_rejects_weak_anti_source() -> None:
    summary = authority.summarize_frequency(
        frequency_hz=80.0,
        ambient_score=_score(-60.0),
        source_score=_score(-30.0),
        anti_scores=[_score(-45.0, 0.18)],
        allowed_anti_deficit_db=6.0,
    )

    assert summary["anti_vs_source_db"] == -15.0
    assert summary["has_authority"] is False


def test_summarize_authority_requires_all_frequencies() -> None:
    summary = authority.summarize_authority([
        {"frequency_hz": 80.0, "has_authority": True},
        {"frequency_hz": 140.0, "has_authority": False},
    ])

    assert summary["frequency_count"] == 2
    assert summary["authority_count"] == 1
    assert summary["all_have_authority"] is False
