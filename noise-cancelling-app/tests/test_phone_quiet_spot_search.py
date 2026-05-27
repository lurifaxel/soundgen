from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"

spec = importlib.util.spec_from_file_location("run_phone_quiet_spot_search", SCRIPT)
assert spec is not None and spec.loader is not None
quiet = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = quiet
spec.loader.exec_module(quiet)


def test_build_refinement_candidates_clamps_and_wraps() -> None:
    center = quiet.Candidate(frequency_hz=45.0, amplitude=0.02, phase_deg=350.0)

    candidates = quiet.build_refinement_candidates(
        center,
        frequency_step_hz=10.0,
        amplitude_step=0.03,
        phase_step_deg=45.0,
        min_frequency_hz=40.0,
        max_frequency_hz=260.0,
        min_amplitude=0.0,
        max_amplitude=0.18,
    )

    assert quiet.Candidate(frequency_hz=40.0, amplitude=0.0, phase_deg=305.0) in candidates
    assert quiet.Candidate(frequency_hz=55.0, amplitude=0.05, phase_deg=35.0) in candidates
    assert all(40.0 <= candidate.frequency_hz <= 260.0 for candidate in candidates)
    assert all(0.0 <= candidate.amplitude <= 0.18 for candidate in candidates)
    assert all(0.0 <= candidate.phase_deg < 360.0 for candidate in candidates)


def test_should_replace_best_uses_reduction_db() -> None:
    assert quiet.should_replace_best({"reduction_db": 0.2}, None) is True
    assert quiet.should_replace_best({"reduction_db": 0.1}, {"reduction_db": 0.2}) is False
    assert quiet.should_replace_best({"reduction_db": 0.3}, {"reduction_db": 0.2}) is True
    assert quiet.should_replace_best({"reduction_db": None}, {"reduction_db": 0.2}) is False
