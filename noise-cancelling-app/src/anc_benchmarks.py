from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCENARIO_DIR = ROOT / "benchmarks" / "scenarios"


class ScenarioRegistryError(ValueError):
    pass


REQUIRED_STRING_FIELDS = {
    "id",
    "noise_family",
    "reference_mode",
    "expected_regime",
    "geometry_id",
}
REQUIRED_INT_FIELDS = {
    "seed",
    "sample_rate",
    "primary_path_delay_samples",
    "secondary_path_taps",
}
REQUIRED_FLOAT_FIELDS = {
    "duration_sec",
    "secondary_decay",
    "snr_db",
    "noise_level_dbfs",
    "blend",
}
REQUIRED_LIST_FIELDS = {"tags"}
OPTIONAL_STRING_FIELDS = {
    "noise_mode",
    "phone_model",
    "phone_os",
    "phone_placement",
    "phone_orientation",
    "speaker_orientation",
    "control_mic_position",
    "experience_mic_position",
    "noise_source_position",
    "room_type",
    "user_posture",
    "fallback_mode",
}
OPTIONAL_LIST_FIELDS = {"allowed_user_controls"}
OPTIONAL_INT_FIELDS = {
    "experience_path_delay_samples",
    "experience_path_taps",
    "tail_samples",
}
OPTIONAL_FLOAT_FIELDS = {
    "experience_decay",
    "phone_to_ear_distance_cm",
    "tail_sec",
}


def _error(path: Path, message: str) -> ScenarioRegistryError:
    return ScenarioRegistryError(f"{path}: {message}")


def _require_type(path: Path, scenario: dict[str, Any], key: str, expected: type) -> None:
    value = scenario.get(key)
    if not isinstance(value, expected) or isinstance(value, bool):
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field '{key}' must be a {expected.__name__}")


def _require_list_of_strings(path: Path, scenario: dict[str, Any], key: str) -> None:
    value = scenario.get(key)
    if not isinstance(value, list) or not value:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field '{key}' must be a non-empty list")
    for item in value:
        if not isinstance(item, str) or not item:
            raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field '{key}' must contain strings only")


def _normalize_scenario(path: Path, scenario: dict[str, Any], index: int) -> dict[str, Any]:
    for key in REQUIRED_STRING_FIELDS:
        if key not in scenario:
            raise _error(path, f"scenario #{index} is missing required field '{key}'")
        _require_type(path, scenario, key, str)

    for key in REQUIRED_INT_FIELDS:
        if key not in scenario:
            raise _error(path, f"scenario #{index} is missing required field '{key}'")
        _require_type(path, scenario, key, int)

    for key in REQUIRED_FLOAT_FIELDS:
        if key not in scenario:
            raise _error(path, f"scenario #{index} is missing required field '{key}'")
        value = scenario.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field '{key}' must be numeric")

    for key in REQUIRED_LIST_FIELDS:
        if key not in scenario:
            raise _error(path, f"scenario #{index} is missing required field '{key}'")
        _require_list_of_strings(path, scenario, key)

    for key in OPTIONAL_STRING_FIELDS:
        if key in scenario and scenario[key] is not None:
            _require_type(path, scenario, key, str)
    for key in OPTIONAL_LIST_FIELDS:
        if key in scenario and scenario[key] is not None:
            _require_list_of_strings(path, scenario, key)
    for key in OPTIONAL_INT_FIELDS:
        if key in scenario and scenario[key] is not None:
            _require_type(path, scenario, key, int)
    for key in OPTIONAL_FLOAT_FIELDS:
        if key in scenario and scenario[key] is not None:
            value = scenario.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field '{key}' must be numeric")

    if "noise_mode" in scenario and scenario["noise_mode"] is not None:
        if not isinstance(scenario["noise_mode"], str) or not scenario["noise_mode"]:
            raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'noise_mode' must be a non-empty string")
    if "noise_mode" not in scenario:
        scenario["noise_mode"] = scenario["noise_family"]
    if scenario["noise_mode"] != scenario["noise_family"]:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' noise_mode must match noise_family")

    blend = float(scenario["blend"])
    if not 0.0 <= blend <= 1.0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'blend' must be between 0 and 1")

    if float(scenario["duration_sec"]) <= 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'duration_sec' must be positive")
    if int(scenario["sample_rate"]) <= 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'sample_rate' must be positive")
    if int(scenario["secondary_path_taps"]) <= 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'secondary_path_taps' must be positive")
    if int(scenario["primary_path_delay_samples"]) < 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'primary_path_delay_samples' must be non-negative")
    if float(scenario["secondary_decay"]) <= 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'secondary_decay' must be positive")
    if "experience_decay" in scenario and scenario["experience_decay"] is not None and float(scenario["experience_decay"]) <= 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'experience_decay' must be positive")
    if "tail_sec" in scenario and scenario["tail_sec"] is not None and float(scenario["tail_sec"]) < 0:
        raise _error(path, f"scenario '{scenario.get('id', '<missing>')}' field 'tail_sec' must be non-negative")

    normalized = dict(scenario)
    normalized["blend"] = blend
    return normalized


def load_scenario_registry(path: str | Path) -> dict[str, Any]:
    registry_path = Path(path)
    try:
        payload = json.loads(registry_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise _error(registry_path, "registry file does not exist") from exc
    except json.JSONDecodeError as exc:
        raise _error(registry_path, f"invalid JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise _error(registry_path, "registry root must be an object")

    schema_version = payload.get("schema_version")
    if not isinstance(schema_version, int) or schema_version < 1:
        raise _error(registry_path, "schema_version must be a positive integer")

    scenario_set = payload.get("scenario_set")
    if not isinstance(scenario_set, str) or not scenario_set:
        raise _error(registry_path, "scenario_set must be a non-empty string")

    scenarios = payload.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise _error(registry_path, "scenarios must be a non-empty list")

    normalized_scenarios = []
    for index, scenario in enumerate(scenarios, start=1):
        if not isinstance(scenario, dict):
            raise _error(registry_path, f"scenario #{index} must be an object")
        normalized_scenarios.append(_normalize_scenario(registry_path, scenario, index))

    return {
        "schema_version": schema_version,
        "scenario_set": scenario_set,
        "description": payload.get("description", ""),
        "scenarios": normalized_scenarios,
    }


def load_scenario_set(name: str) -> dict[str, Any]:
    return load_scenario_registry(SCENARIO_DIR / f"{name}.json")


def load_scenario_sets(*names: str) -> dict[str, dict[str, Any]]:
    return {name: load_scenario_set(name) for name in names}
