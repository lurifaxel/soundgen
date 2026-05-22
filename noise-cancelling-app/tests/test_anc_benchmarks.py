from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_benchmarks import ScenarioRegistryError, load_scenario_registry, load_scenario_set  # noqa: E402


def test_load_scenario_set_returns_normalized_registry() -> None:
    registry = load_scenario_set("synthetic_train")

    assert registry["schema_version"] == 1
    assert registry["scenario_set"] == "synthetic_train"
    assert len(registry["scenarios"]) == 6
    first = registry["scenarios"][0]
    assert first["noise_mode"] == first["noise_family"] == "white"
    assert first["blend"] == 0.2
    assert first["tags"] == ["synthetic", "train", "white"]


def test_load_phone_validation_registry_includes_product_fields() -> None:
    registry = load_scenario_set("phone_placement_validation")
    scenario = registry["scenarios"][0]

    assert scenario["phone_placement"] == "bedside_table"
    assert scenario["experience_mic_position"] == "ear_proxy_left"
    assert scenario["experience_path_taps"] == 40
    assert scenario["experience_decay"] == 0.84


def test_load_no_signal_registry_includes_tail_metadata() -> None:
    registry = load_scenario_set("no_signal")
    scenario = registry["scenarios"][0]

    assert scenario["tail_sec"] == 1.0
    assert scenario["noise_mode"] == "blend"


def test_load_scenario_registry_rejects_invalid_schema(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text(
        """{
  "schema_version": 1,
  "scenario_set": "broken",
  "scenarios": [
    {
      "id": "missing-seed",
      "noise_family": "white",
      "noise_mode": "white",
      "duration_sec": 2.0,
      "sample_rate": 48000,
      "primary_path_delay_samples": 16,
      "secondary_path_taps": 24,
      "secondary_decay": 0.88,
      "snr_db": 6.0,
      "noise_level_dbfs": -16.0,
      "geometry_id": "broken-geom",
      "reference_mode": "synthetic_reference",
      "expected_regime": "broadband",
      "tags": ["broken"],
      "blend": 0.2
    }
  ]
}""",
        encoding="utf-8",
    )

    try:
        load_scenario_registry(path)
        raise AssertionError("expected ScenarioRegistryError")
    except ScenarioRegistryError as exc:
        assert "missing required field 'seed'" in str(exc)
