from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_authority_gate_loop.py"

spec = importlib.util.spec_from_file_location("run_phone_authority_gate_loop", SCRIPT)
assert spec is not None and spec.loader is not None
gate_loop = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = gate_loop
spec.loader.exec_module(gate_loop)


def _report(*, source_delta: float, anti_delta: float, source_values: list[float], anti_values: list[float]) -> dict:
    now = datetime.now(timezone.utc)
    samples = []
    for index in range(4):
        samples.append({"phone_updated_utc": (now + timedelta(seconds=index)).isoformat()})
    return {
        "source_tone_delta_db": source_delta,
        "anti_tone_delta_db": anti_delta,
        "probe_rounds": [
            {"source_tone_delta_db": source_values[0], "anti_tone_delta_db": anti_values[0]},
            {"source_tone_delta_db": source_values[1], "anti_tone_delta_db": anti_values[1]},
            {"source_tone_delta_db": source_values[2], "anti_tone_delta_db": anti_values[2]},
        ],
        "segments": {
            "source": {"tone_clipping_fraction": 0.0},
            "anti": {"tone_clipping_fraction": 0.0},
        },
        "initial_phone_status": {
            "updated_utc": now.isoformat(),
            "screen": "phone-noise-source",
            "connection_state": "connected",
            "audio_primed": True,
            "mic_meter": {"ok": True, "rms_dbfs": -60.0},
        },
        "config": {
            "frequency_hz": 180.0,
            "source_amplitude": 0.04,
        },
        "calibrated_anti_amplitude": 0.018,
        "artifacts": {
            "report": "/tmp/report.json",
            "samples": "/tmp/samples.jsonl",
        },
        "_samples": samples,
    }


def test_summarize_candidate_accepts_a_viable_condition() -> None:
    report = _report(
        source_delta=11.5,
        anti_delta=3.0,
        source_values=[10.5, 11.2, 12.0],
        anti_values=[2.4, 3.0, 3.5],
    )

    candidate = gate_loop.summarize_candidate(report, report["_samples"])

    assert candidate["passes"] is True
    assert candidate["source_over_ambient_db"] == 11.5
    assert candidate["anti_vs_source_db"] == -8.5
    assert candidate["repeat_variation_db"] == 1.5
    assert candidate["telemetry_fresh"] is True


def test_summarize_candidate_reports_reject_reasons() -> None:
    report = _report(
        source_delta=6.5,
        anti_delta=-5.0,
        source_values=[6.5, 10.5, 6.0],
        anti_values=[-4.0, -5.0, -4.5],
    )
    report["segments"]["source"]["tone_clipping_fraction"] = 0.2

    candidate = gate_loop.summarize_candidate(report, report["_samples"])

    assert candidate["passes"] is False
    assert "source-over-ambient tone delta below 8 dB" in candidate["reject_reasons"]
    assert "repeat variation above 3 dB" in candidate["reject_reasons"]
    assert "clipping or saturation detected" in candidate["reject_reasons"]


def test_select_recommended_candidate_prefers_the_stronger_passing_condition() -> None:
    weak = {
        "passes": True,
        "source_over_ambient_db": 8.1,
        "anti_vs_source_db": -9.9,
        "repeat_variation_db": 2.8,
    }
    strong = {
        "passes": True,
        "source_over_ambient_db": 11.0,
        "anti_vs_source_db": -2.0,
        "repeat_variation_db": 0.5,
    }

    selected = gate_loop.select_recommended_candidate([weak, strong])

    assert selected == strong
