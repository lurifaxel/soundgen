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
