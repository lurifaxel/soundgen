from __future__ import annotations

import json
import os
from dataclasses import dataclass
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
