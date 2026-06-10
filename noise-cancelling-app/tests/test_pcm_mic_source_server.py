from __future__ import annotations

import importlib.util
import json
import threading
import urllib.request
from pathlib import Path

import numpy as np
import pytest
import scipy.io.wavfile as wavfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phone_noise_lab_server.py"

spec = importlib.util.spec_from_file_location("phone_noise_lab_server", SCRIPT)
assert spec is not None and spec.loader is not None
server_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server_mod)


# The five MediaRecorder.AudioSource values the new expo-pcm-mic-source module
# actually wires on Android (per docs/adrs/0001-android-mic-source-native-module.md).
# "default" is the OS-default source. We assert the server round-trips a capture for
# each one, which is the contract the on-device native module will hit.
PCM_MIC_SOURCES = [
    "default",
    "unprocessed",
    "voice_recognition",
    "voice_communication",
    "voice_performance",
]


def _start_server(tmp_path: Path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    state = server_mod.PhoneNoiseLabState(run_dir, "http://127.0.0.1:0", 48_000)
    server = server_mod.PhoneNoiseLabServer(("127.0.0.1", 0), server_mod.PhoneNoiseLabHandler, state)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5.0) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _make_sine_samples(sample_rate: int, duration_sec: float, frequency_hz: float) -> list[float]:
    count = int(round(sample_rate * duration_sec))
    t = np.arange(count, dtype=np.float32) / float(sample_rate)
    samples = (0.1 * np.sin(2.0 * np.pi * frequency_hz * t)).astype(np.float32)
    return samples.tolist()


def _send_capture(
    base_url: str,
    source: str,
    *,
    sample_rate: int = 16_000,
    duration_sec: float = 0.25,
) -> dict[str, object]:
    """Simulate what the phone app does after the new native module produces a buffer.

    The phone app will set `label` to the active mic source so the on-disk artifact
    is self-describing during debugging. We use the same convention here.
    """
    return _post_json(
        f"{base_url}/api/phone-raw-audio",
        {
            "capture_id": f"smoke_{source}",
            "label": f"pcm_mic_source_smoke/{source}",
            "sample_rate": sample_rate,
            "samples": _make_sine_samples(sample_rate, duration_sec, 180.0),
        },
    )


@pytest.mark.parametrize("source", PCM_MIC_SOURCES)
def test_pcm_mic_source_round_trips_per_source(source: str, tmp_path: Path) -> None:
    """The server's phone_raw_audio contract must accept a capture for every source
    the new native module can request, and persist an artifact whose source name is
    recoverable from the label and metadata sidecar.
    """
    server, _thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        result = _send_capture(base_url, source)
        assert result["ok"] is True
        capture = result["capture"]
        assert capture["label"] == f"pcm_mic_source_smoke/{source}"
        assert capture["capture_id"] == f"smoke_{source}"

        wav_path = Path(capture["wav_path"])
        meta_path = Path(capture["metadata_path"])
        assert wav_path.exists()
        assert meta_path.exists()

        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        assert metadata["label"] == f"pcm_mic_source_smoke/{source}"
        assert metadata["sample_rate"] == 16_000
        assert metadata["sample_count"] == int(round(16_000 * 0.25))
        assert metadata["duration_sec"] == pytest.approx(0.25, abs=1e-3)

        # The WAV must be readable at the requested sample rate. The decode is what
        # the offline scorer in scripts/ will later rely on for the on-device sweep.
        actual_rate, frames = wavfile.read(wav_path)
        assert actual_rate == 16_000
        assert frames.dtype == np.float32
        assert frames.shape[0] == int(round(16_000 * 0.25))
    finally:
        server.shutdown()
        server.server_close()
