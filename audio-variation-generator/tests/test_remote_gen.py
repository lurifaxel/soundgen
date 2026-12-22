import os
from unittest.mock import MagicMock

import numpy as np
import pytest
import soundfile as sf

from audio_variation_baker.variation_engine.remote_gen import (
    RemoteSfxResult,
    edit_local_sfx,
    generate_local_sfx,
    generate_remote_sfx,
)


def test_generate_remote_sfx_mock(mocker):
    response = MagicMock()
    response.read.return_value = b"audio-bytes"
    response.headers = {"character-cost": "100"}
    response.__enter__.return_value = response
    urlopen = mocker.patch(
        "audio_variation_baker.variation_engine.remote_gen.urlopen",
        return_value=response,
    )
    mocker.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "test-key"})

    result = generate_remote_sfx(
        prompt="test prompt",
        duration_seconds=1.0,
        prompt_influence=0.5,
    )

    assert result.audio_bytes == b"audio-bytes"
    assert result.output_format == "mp3_44100_128"
    assert result.character_cost == "100"
    assert urlopen.call_args.args[0].headers["Xi-api-key"] == "test-key"


def test_generate_remote_sfx_no_api_key(mocker):
    mocker.patch.dict(os.environ, {}, clear=True)
    with pytest.raises(ValueError, match="ELEVENLABS_API_KEY"):
        generate_remote_sfx(prompt="test")


def test_generate_local_sfx_runs_installed_cli(tmp_path):
    cli_path = tmp_path / "sa3"
    cli_path.write_text(
        "#!/usr/bin/env python3\n"
        "from pathlib import Path\n"
        "import sys\n"
        "Path(sys.argv[sys.argv.index('--out') + 1]).write_bytes(b'RIFF-local')\n"
    )
    cli_path.chmod(0o755)

    result = generate_local_sfx(
        prompt="rocket thruster",
        duration_seconds=2.0,
        cli_path=str(cli_path),
    )

    assert result.audio_bytes == b"RIFF-local"
    assert result.output_format == "wav"


def test_resolve_local_stable_audio_discovers_nested_install(tmp_path, mocker):
    from audio_variation_baker.variation_engine.remote_gen import _resolve_local_stable_audio_path

    executable = tmp_path / "stable-audio-3" / "stable-audio-3" / "optimized" / "mlx" / "sa3"
    executable.parent.mkdir(parents=True)
    executable.write_text("#!/bin/sh\n")
    executable.chmod(0o755)
    mocker.patch("audio_variation_baker.variation_engine.remote_gen.Path.home", return_value=tmp_path)
    mocker.patch("audio_variation_baker.variation_engine.remote_gen.shutil.which", return_value=None)

    assert _resolve_local_stable_audio_path() == executable


def test_edit_local_sfx_uses_source_duration(tmp_path, mocker):
    cli_path = tmp_path / "sa3"
    cli_path.write_text("#!/bin/sh\n")
    cli_path.chmod(0o755)
    source_path = tmp_path / "source.wav"
    sf.write(source_path, np.zeros(22050, dtype=np.float32), 44100)
    captured = {}

    def fake_run(args, output_format="wav"):
        captured["args"] = args
        return RemoteSfxResult(audio_bytes=b"edited", output_format=output_format)

    mocker.patch(
        "audio_variation_baker.variation_engine.remote_gen._run_local_stable_audio",
        side_effect=fake_run,
    )

    edit_local_sfx(
        source_path=str(source_path),
        prompt="deeper",
        cli_path=str(cli_path),
    )

    seconds_index = captured["args"].index("--seconds") + 1
    assert float(captured["args"][seconds_index]) == pytest.approx(0.5)


def test_local_audio_retries_non_finite_fp16_output_in_fp32(mocker):
    from audio_variation_baker.variation_engine.remote_gen import _run_local_stable_audio_with_fallback

    calls = []

    def fake_run(args, output_format="wav"):
        calls.append(args)
        if len(calls) == 1:
            raise RuntimeError("Local Stable Audio failed: non-finite samples (NaN/Inf)")
        return RemoteSfxResult(audio_bytes=b"stable", output_format=output_format)

    mocker.patch(
        "audio_variation_baker.variation_engine.remote_gen._run_local_stable_audio",
        side_effect=fake_run,
    )

    result = _run_local_stable_audio_with_fallback(
        ["sa3", "--dit-dtype", "fp16", "--out", "edited.wav"]
    )

    assert result.audio_bytes == b"stable"
    assert calls[1][calls[1].index("--dit-dtype") + 1] == "fp32"


def test_local_editing_weights_ready_checks_encoder(tmp_path, mocker):
    from audio_variation_baker.variation_engine.remote_gen import local_editing_weights_ready

    cli_path = tmp_path / "sa3"
    cli_path.write_text("#!/bin/sh\n")
    cli_path.chmod(0o755)
    encoder = tmp_path / "models" / "mlx" / "same_s_encoder_f32.npz"
    encoder.parent.mkdir(parents=True)

    assert local_editing_weights_ready("sm-sfx", str(cli_path)) is False
    encoder.write_bytes(b"weights")
    assert local_editing_weights_ready("sm-sfx", str(cli_path)) is True
