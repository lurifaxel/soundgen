from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_pcm_mic_source_smoke.py"

spec = importlib.util.spec_from_file_location("run_pcm_mic_source_smoke", SCRIPT)
assert spec is not None and spec.loader is not None
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def test_marker_mismatches_accepts_expected_values() -> None:
    status = {
        "app_marker": smoke.EXPECTED_APP_MARKER,
        "pcm_mic_js_marker": smoke.EXPECTED_PCM_MIC_JS_MARKER,
        "pcm_mic_native_marker": smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
    }

    assert smoke.marker_mismatches(
        status,
        expected_app_marker=smoke.EXPECTED_APP_MARKER,
        expected_pcm_js_marker=smoke.EXPECTED_PCM_MIC_JS_MARKER,
        expected_pcm_native_marker=smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
    ) == []


def test_marker_mismatches_uses_runtime_native_marker_fallback() -> None:
    status = {
        "app_marker": smoke.EXPECTED_APP_MARKER,
        "pcm_mic_js_marker": smoke.EXPECTED_PCM_MIC_JS_MARKER,
        "pcm_mic_runtime": {
            "native_marker": smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
        },
    }

    assert smoke.app_marker_values(status)["pcm_mic_native_marker"] == smoke.EXPECTED_PCM_MIC_NATIVE_MARKER
    assert smoke.marker_mismatches(
        status,
        expected_app_marker=smoke.EXPECTED_APP_MARKER,
        expected_pcm_js_marker=smoke.EXPECTED_PCM_MIC_JS_MARKER,
        expected_pcm_native_marker=smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
    ) == []


def test_marker_mismatches_names_stale_app_marker() -> None:
    mismatches = smoke.marker_mismatches(
        {
            "app_marker": "old",
            "pcm_mic_js_marker": smoke.EXPECTED_PCM_MIC_JS_MARKER,
            "pcm_mic_native_marker": smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
        },
        expected_app_marker=smoke.EXPECTED_APP_MARKER,
        expected_pcm_js_marker=smoke.EXPECTED_PCM_MIC_JS_MARKER,
        expected_pcm_native_marker=smoke.EXPECTED_PCM_MIC_NATIVE_MARKER,
    )

    assert mismatches == [
        "app_marker expected "
        + repr(smoke.EXPECTED_APP_MARKER)
        + ", got 'old'",
    ]
