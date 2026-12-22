from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ELEVENLABS_SOUND_EFFECTS_URL = "https://api.elevenlabs.io/v1/sound-generation"
DEFAULT_MODEL_ID = "eleven_text_to_sound_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"

try:
    from dotenv import find_dotenv, load_dotenv
except ImportError:  # pragma: no cover - optional dev dependency
    find_dotenv = None
    load_dotenv = None


def _load_local_env() -> None:
    if load_dotenv is None:
        return

    dotenv_path = None
    if find_dotenv is not None:
        dotenv_path = find_dotenv(usecwd=True)

    if dotenv_path:
        load_dotenv(dotenv_path, override=False)
    else:
        load_dotenv(override=False)


_load_local_env()


@dataclass(frozen=True)
class RemoteSfxResult:
    audio_bytes: bytes
    output_format: str
    character_cost: str | None = None


FAL_TEXT_TO_SFX_MODEL = "fal-ai/stable-audio-3/small/sfx/text-to-audio"
FAL_AUDIO_TO_AUDIO_SFX_MODEL = "fal-ai/stable-audio-3/small/sfx/audio-to-audio"
LOCAL_STABLE_AUDIO_MODELS = ["sm-sfx", "sm-music", "medium"]
LOCAL_STABLE_AUDIO_MODEL = "sm-sfx"
DEFAULT_LOCAL_STABLE_AUDIO_PATH = (
    "~/stable-audio-3/optimized/mlx/sa3"
)


def _resolve_api_key(api_key: str | None) -> str:
    resolved = api_key or os.getenv("ELEVENLABS_API_KEY")
    if not resolved:
        raise ValueError(
            "ElevenLabs API key is required. Pass api_key or set ELEVENLABS_API_KEY."
        )
    return resolved


def _build_url(output_format: str | None) -> str:
    if not output_format:
        return ELEVENLABS_SOUND_EFFECTS_URL
    return f"{ELEVENLABS_SOUND_EFFECTS_URL}?{urlencode({'output_format': output_format})}"


def _guess_extension(output_format: str | None) -> str:
    if not output_format:
        return ".mp3"

    prefix = output_format.split("_", 1)[0].lower()
    return {
        "mp3": ".mp3",
        "wav": ".wav",
        "pcm": ".wav",
        "ogg": ".ogg",
        "flac": ".flac",
        "aac": ".aac",
        "m4a": ".m4a",
        "ulaw": ".ulaw",
        "alaw": ".alaw",
    }.get(prefix, ".mp3")


def generate_remote_sfx(
    prompt: str,
    api_key: str | None = None,
    duration_seconds: float | None = None,
    prompt_influence: float = 0.3,
    loop: bool = False,
    model_id: str = DEFAULT_MODEL_ID,
    output_format: str | None = DEFAULT_OUTPUT_FORMAT,
) -> RemoteSfxResult:
    """
    Generate a sound effect via ElevenLabs sound-generation API.

    The endpoint currently documents these request fields:
    text, loop, duration_seconds, prompt_influence, model_id, plus the
    output_format query parameter and xi-api-key header.
    """
    payload: dict[str, Any] = {"text": prompt}

    if loop:
        payload["loop"] = True
    if duration_seconds is not None:
        payload["duration_seconds"] = duration_seconds
    if prompt_influence is not None:
        payload["prompt_influence"] = prompt_influence
    if model_id:
        payload["model_id"] = model_id

    request = Request(
        _build_url(output_format),
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "xi-api-key": _resolve_api_key(api_key),
        },
        method="POST",
    )

    try:
        with urlopen(request) as response:
            audio_bytes = response.read()
            character_cost = response.headers.get("character-cost")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"ElevenLabs sound generation failed with HTTP {exc.code}: {detail}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"ElevenLabs sound generation request failed: {exc}") from exc

    return RemoteSfxResult(
        audio_bytes=audio_bytes,
        output_format=output_format or DEFAULT_OUTPUT_FORMAT,
        character_cost=character_cost,
    )


def remote_sfx_extension(output_format: str | None) -> str:
    return _guess_extension(output_format)


def _resolve_fal_key(api_key: str | None = None) -> str:
    resolved = api_key or os.getenv("FAL_KEY")
    if not resolved:
        raise ValueError("fal.ai API key is required. Set FAL_KEY in .env.")
    return resolved


def _fal_audio_url(result: dict[str, Any]) -> str:
    audio = result.get("audio") or result.get("audio_file")
    if isinstance(audio, dict) and audio.get("url"):
        return str(audio["url"])
    raise RuntimeError("fal.ai returned no audio file.")


def _download_url(url: str) -> bytes:
    try:
        with urlopen(url) as response:
            return response.read()
    except (HTTPError, URLError) as exc:
        raise RuntimeError(f"Could not download fal.ai audio result: {exc}") from exc


def generate_fal_sfx(
    prompt: str,
    model_id: str = FAL_TEXT_TO_SFX_MODEL,
    duration_seconds: float | None = None,
    output_format: str = "mp3",
    api_key: str | None = None,
) -> RemoteSfxResult:
    """Generate a sound effect with a fal.ai hosted Stable Audio model."""
    try:
        import fal_client
    except ImportError as exc:
        raise RuntimeError("Install fal-client with: pip install fal-client") from exc

    key = _resolve_fal_key(api_key)
    os.environ["FAL_KEY"] = key
    arguments: dict[str, Any] = {"prompt": prompt, "output_format": output_format}
    if duration_seconds is not None and duration_seconds > 0:
        arguments["duration"] = duration_seconds

    result = fal_client.subscribe(model_id, arguments=arguments, with_logs=False)
    return RemoteSfxResult(
        audio_bytes=_download_url(_fal_audio_url(result)),
        output_format=output_format,
    )


def edit_fal_sfx(
    source_path: str,
    prompt: str,
    model_id: str = FAL_AUDIO_TO_AUDIO_SFX_MODEL,
    noise_level: float = 0.65,
    api_key: str | None = None,
) -> RemoteSfxResult:
    """Transform an existing sound with a fal.ai Stable Audio prompt."""
    try:
        import fal_client
    except ImportError as exc:
        raise RuntimeError("Install fal-client with: pip install fal-client") from exc

    key = _resolve_fal_key(api_key)
    os.environ["FAL_KEY"] = key
    source_url = fal_client.upload_file(source_path)
    result = fal_client.subscribe(
        model_id,
        arguments={
            "prompt": prompt,
            "audio_url": source_url,
            "init_noise_level": max(0.1, min(1.0, noise_level)),
            "output_format": "mp3",
        },
        with_logs=False,
    )
    return RemoteSfxResult(
        audio_bytes=_download_url(_fal_audio_url(result)),
        output_format="mp3",
    )


def _resolve_local_stable_audio_path(cli_path: str | None = None) -> Path:
    configured = cli_path or os.getenv("STABLE_AUDIO_LOCAL_PATH")
    candidates: list[Path] = []
    if configured:
        candidates.append(Path(configured).expanduser())
    discovered = shutil.which("sa3")
    if discovered:
        candidates.append(Path(discovered))
    candidates.extend(
        [
            Path(DEFAULT_LOCAL_STABLE_AUDIO_PATH).expanduser(),
            Path.home() / "stable-audio-3" / "stable-audio-3" / "optimized" / "mlx" / "sa3",
            Path.cwd() / "stable-audio-3" / "optimized" / "mlx" / "sa3",
            Path.cwd() / "stable-audio-3" / "stable-audio-3" / "optimized" / "mlx" / "sa3",
        ]
    )
    for candidate in candidates:
        path = candidate / "sa3" if candidate.is_dir() else candidate
        if path.exists() and os.access(path, os.X_OK):
            return path
    if configured:
        raise ValueError(f"Local Stable Audio is not executable: {Path(configured).expanduser()}")
    raise ValueError(
        "Local Stable Audio was not found. Install it, put sa3 on PATH, or set "
        "STABLE_AUDIO_LOCAL_PATH to the sa3 executable."
    )


def local_editing_weights_ready(
    model_id: str = LOCAL_STABLE_AUDIO_MODEL,
    cli_path: str | None = None,
) -> bool:
    """Return whether the codec encoder required for local editing is installed."""
    local_path = _resolve_local_stable_audio_path(cli_path)
    encoder = "same_l_encoder_f32.npz" if model_id == "medium" else "same_s_encoder_f32.npz"
    return (local_path.parent / "models" / "mlx" / encoder).exists()


def _run_local_stable_audio(
    args: list[str],
    output_format: str = "wav",
) -> RemoteSfxResult:
    command_env = os.environ.copy()
    # Xet can stall on some macOS installations. The regular Hub downloader is reliable.
    command_env.setdefault("HF_HUB_DISABLE_XET", "1")
    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=600,
            env=command_env,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Local Stable Audio timed out after 10 minutes.") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not start Local Stable Audio: {exc}") from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(
            f"Local Stable Audio failed with exit code {completed.returncode}: {detail}"
        )

    output_path = Path(args[args.index("--out") + 1])
    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError("Local Stable Audio produced no audio file.")
    return RemoteSfxResult(
        audio_bytes=output_path.read_bytes(),
        output_format=output_format,
    )


def _run_local_stable_audio_with_fallback(
    args: list[str],
    output_format: str = "wav",
) -> RemoteSfxResult:
    """Retry FP16 failures in FP32 when MLX produces non-finite audio."""
    try:
        return _run_local_stable_audio(args, output_format=output_format)
    except RuntimeError as exc:
        message = str(exc)
        if "non-finite samples" not in message or "--dit-dtype" not in args:
            raise
        dtype_index = args.index("--dit-dtype") + 1
        if args[dtype_index] == "fp32":
            raise
        retry_args = list(args)
        retry_args[dtype_index] = "fp32"
        return _run_local_stable_audio(retry_args, output_format=output_format)


def generate_local_sfx(
    prompt: str,
    model_id: str = LOCAL_STABLE_AUDIO_MODEL,
    duration_seconds: float | None = None,
    cli_path: str | None = None,
    steps: int = 8,
    cfg: float = 1.0,
    apg: float = 1.0,
    seed: int | None = None,
    negative_prompt: str | None = None,
    dit_dtype: str = "fp16",
) -> RemoteSfxResult:
    """Generate a sound effect with the local Stable Audio MLX CLI."""
    local_path = _resolve_local_stable_audio_path(cli_path)
    with tempfile.TemporaryDirectory(prefix="audio-variation-local-") as temp_dir:
        output_path = Path(temp_dir) / "generated.wav"
        model = model_id or LOCAL_STABLE_AUDIO_MODEL
        decoder = "same-l" if model == "medium" else "same-s"
        args = [
            str(local_path),
            "--dit",
            model,
            "--decoder",
            decoder,
            "--steps",
            str(max(1, min(16, int(steps)))),
            "--cfg",
            str(max(0.0, min(10.0, float(cfg)))),
            "--apg",
            str(max(0.0, min(10.0, float(apg)))),
            "--dit-dtype",
            dit_dtype if dit_dtype in {"fp16", "fp32"} else "fp16",
            "--prompt",
            prompt,
            "--out",
            str(output_path),
        ]
        if duration_seconds is not None and duration_seconds > 0:
            args.extend(["--seconds", str(duration_seconds)])
        if seed is not None:
            args.extend(["--seed", str(int(seed))])
        if negative_prompt and negative_prompt.strip():
            args.extend(["--negative-prompt", negative_prompt.strip()])
        return _run_local_stable_audio_with_fallback(args)


def _local_audio_input(source_path: str, temp_dir: str) -> tuple[str, float]:
    """Convert source audio to the 44.1 kHz PCM WAV format expected by Stable Audio."""
    try:
        import librosa
        import soundfile as sf
    except ImportError as exc:
        raise RuntimeError(
            "Local editing needs librosa and soundfile to convert non-WAV audio."
        ) from exc

    try:
        audio, sample_rate = librosa.load(source_path, sr=44100, mono=False)
    except Exception as exc:
        raise RuntimeError(f"Could not read source audio for local editing: {exc}") from exc

    converted_path = Path(temp_dir) / "source.wav"
    sample_count = audio.shape[-1] if getattr(audio, "ndim", 1) > 1 else len(audio)
    duration_seconds = sample_count / sample_rate if sample_rate else 0.0
    if getattr(audio, "ndim", 1) == 2:
        audio = audio.T
    sf.write(converted_path, audio, sample_rate, subtype="PCM_16")
    return str(converted_path), duration_seconds


def edit_local_sfx(
    source_path: str,
    prompt: str,
    model_id: str = LOCAL_STABLE_AUDIO_MODEL,
    noise_level: float = 0.65,
    cli_path: str | None = None,
    steps: int = 8,
    cfg: float = 1.0,
    apg: float = 1.0,
    seed: int | None = None,
    negative_prompt: str | None = None,
    dit_dtype: str = "fp16",
) -> RemoteSfxResult:
    """Edit an existing sound with the local Stable Audio MLX CLI."""
    local_path = _resolve_local_stable_audio_path(cli_path)
    with tempfile.TemporaryDirectory(prefix="audio-variation-local-edit-") as temp_dir:
        input_path, duration_seconds = _local_audio_input(source_path, temp_dir)
        output_path = Path(temp_dir) / "edited.wav"
        model = model_id or LOCAL_STABLE_AUDIO_MODEL
        decoder = "same-l" if model == "medium" else "same-s"
        args = [
            str(local_path),
            "--dit",
            model,
            "--decoder",
            decoder,
            "--steps",
            str(max(1, min(16, int(steps)))),
            "--cfg",
            str(max(0.0, min(10.0, float(cfg)))),
            "--apg",
            str(max(0.0, min(10.0, float(apg)))),
            "--dit-dtype",
            dit_dtype if dit_dtype in {"fp16", "fp32"} else "fp16",
            "--prompt",
            prompt,
            "--init-audio",
            input_path,
            "--init-noise-level",
            str(max(0.1, min(1.0, noise_level))),
            "--seconds",
            str(max(0.1, duration_seconds)),
            "--out",
            str(output_path),
        ]
        if seed is not None:
            args.extend(["--seed", str(int(seed))])
        if negative_prompt and negative_prompt.strip():
            args.extend(["--negative-prompt", negative_prompt.strip()])
        return _run_local_stable_audio_with_fallback(args)
