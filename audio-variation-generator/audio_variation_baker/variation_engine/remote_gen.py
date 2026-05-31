import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
import numpy as np
import io
import soundfile as sf

# Load environment variables from .env file if it exists
load_dotenv()

def generate_remote_sfx(
    prompt: str,
    duration_seconds: float = None,
    prompt_influence: float = 0.3,
) -> tuple[np.ndarray, int]:
    """
    Generates a sound effect using a remote text-to-audio API.
    Returns (audio_data, sample_rate).
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY environment variable not set")

    client = ElevenLabs(api_key=api_key)

    # Call the sound effects API
    # Note: Using the convert method as discovered in research
    audio_iterator = client.text_to_sound_effects.convert(
        text=prompt,
        duration_seconds=duration_seconds,
        prompt_influence=prompt_influence,
    )

    # Collect all chunks from the iterator
    audio_bytes = b"".join(chunk for chunk in audio_iterator)

    # Read bytes into numpy array
    with io.BytesIO(audio_bytes) as audio_io:
        data, sr = sf.read(audio_io)

    return data.astype(np.float32), int(sr)
