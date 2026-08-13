# Audio Variation Generator — Python Engine

The core engine for generating high-quality, seed-based audio variations for game assets. It uses studio-grade DSP via Spotify's `pedalboard` and stochastic augmentation via `audiomentations`.

## Features
- **High-Quality DSP**: Pitch shifting, EQ, and time stretching that preserves transients.
- **Seed-Based**: Reproduce the exact same variation pack using the same seed.
- **Analysis & Quality Control**: Automatically filters out variations that clip or are too silent.
- **Unity Ready**: Exports a `variation_pack.json` metadata file for easy integration.

## Installation

Requires Python 3.11+.

```bash
pip install -r requirements.txt
```

### API key setup

The web app and CLI load `ELEVENLABS_API_KEY` from a local `.env` file.
Copy the example file, then replace the placeholder with your key:

```bash
cp .env.example .env
```

Keep `.env` private. It is ignored by Git.

## Usage

### Batch CLI
Generate variations from the command line:

```bash
export PYTHONPATH=$PYTHONPATH:.
python audio_variation_baker/cli.py input/footstep_*.wav \
  --pack-name footstep_wood \
  --num 20 \
  --amount 0.35 \
  --seed 42 \
  --out exports/footstep_wood
```

**Arguments:**
- `inputs`: Path to source WAV files (supports globs).
- `--pack-name`: Base name for the generated pack and files.
- `--num`: Number of variations to generate (default: 20).
- `--amount`: Intensity of variations (0.0 to 1.0, default: 0.35).
- `--seed`: Random seed for reproducibility (default: 42).
- `--out`: Output directory.

### Gradio Web UI
Launch a local web interface for interactive experimentation:

```bash
python audio_variation_baker/app.py
```
Open the URL (usually `http://127.0.0.1:7860`) in your browser to upload files and preview variations.
The app watches the repository and reloads automatically after Python or editor asset changes.

### Providers and credentials

The Source page can generate with ElevenLabs, fal.ai, or Local Stable Audio.
Choose the provider, then choose a searchable model. fal.ai and Local Stable
Audio editing use the selected source audio and your edit prompt.

Add these credentials to `.env`:

```env
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
FAL_KEY=your_fal_api_key_here
# Optional. The default is ~/stable-audio-3/optimized/mlx/sa3.
# STABLE_AUDIO_LOCAL_PATH=/Users/your-name/stable-audio-3/optimized/mlx/sa3
```

Install the fal.ai client once after updating dependencies:

```bash
pip install -r requirements.txt
```

Use **Edit Source** for prompt-guided audio editing. Lower edit strength
preserves more of the original. Higher strength creates a larger change.

### Local Stable Audio

Install the Apple Silicon MLX version using the official bootstrap command:

```bash
curl -LsSf https://raw.githubusercontent.com/Stability-AI/stable-audio-3/main/optimized/mlx/bootstrap.sh | bash
```

Choose `sm-sfx` during setup. The app uses `~/stable-audio-3/optimized/mlx/sa3`
by default. Set `STABLE_AUDIO_LOCAL_PATH` when using another installation path.
Local generation and editing produce WAV files without API credits.
If the first model download stalls, add `HF_HUB_DISABLE_XET=1` to `.env` and restart the app.

Local model settings include sampling steps, prompt guidance, adaptive guidance,
seed, negative prompt, and compute precision. The app selects `same-s` for the
small models and `same-l` for `medium`. `sm-sfx` is the recommended default.

Generated source sounds and variation ZIP files are saved under:

```text
~/Downloads/Audio Variation Generator/
```

## Technical Details

### DSP Pipeline
1. **Load**: Source files are resampled to 44.1kHz.
2. **Transform**:
   - `pedalboard.PitchShift`: Subtle semitone changes.
   - `audiomentations.TimeStretch`: Micro-timing variations.
   - `pedalboard.PeakFilter`: Spectral tilt and EQ jitter.
   - `audiomentations.AddGaussianNoise`: Subtle body variation.
3. **Validate**: Rejects candidates with clipping or low amplitude.
4. **Export**: Saves WAV files and a JSON metadata manifest.

### Metadata Schema
The `variation_pack.json` provides Unity with the necessary context:
```json
{
  "pack_name": "footstep_wood",
  "files": [
    { "path": "footstep_wood_var_001.wav", "duration_ms": 284 }
  ],
  "playback": {
    "volume_jitter": [0.96, 1.04],
    "pitch_jitter": [0.98, 1.02]
  }
}
```
