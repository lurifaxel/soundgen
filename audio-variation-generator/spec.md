# Audio Variation Generator — POC Spec

Goal: Build a local Mac-compatible POC that turns 1–10 short WAV files into a game-ready variation pack, aiming at the Unity plugin-market to begin with.

Core value proposition:

5 source sounds → feels like 50

This is not a text-to-audio tool, not a Unity plugin yet, and not realtime generation. It is an offline WAV-to-WAV variation baker for game audio assets.

⸻

Target Sounds

Focus only on short one-shot sounds:

* footsteps
* impacts
* cloth/foley
* UI clicks

Do not support music, voice, long ambience loops, or realtime generation in the POC.

⸻

Tech Stack

Use Python first.

Required:

Python 3.11+
numpy
scipy
soundfile
pydantic
gradio

Optional only if useful:

librosa
torchaudio

Avoid:

LLMs
cloud APIs
diffusion models
large ML models
Unity runtime code

⸻

Architecture

Keep the core engine independent from UI.

audio_variation_baker/
├── app.py                  # Gradio UI
├── cli.py                  # Batch CLI
├── variation_engine/
│   ├── io.py
│   ├── analysis.py
│   ├── transforms.py
│   ├── pipeline.py
│   ├── quality.py
│   ├── metadata.py
│   └── export.py
└── exports/

The core library must be callable from CLI now and from Unity later.

⸻

Core API

Implement:

def generate_pack(
    input_paths: list[str],
    output_dir: str,
    pack_name: str,
    category: str = "auto",
    num_outputs: int = 20,
    variation_amount: float = 0.35,
    seed: int = 42,
    sample_rate: int = 44100,
) -> dict:
    ...

⸻

Processing Pipeline

For each pack:

source WAV(s)
→ analyze
→ generate extra candidates
→ reject bad candidates
→ loudness-match
→ export WAVs + metadata
→ generate preview/repetition test

Generate more candidates than needed, e.g. 40 candidates for 20 final outputs.

⸻

DSP Variation Techniques

Use subtle, seed-based DSP transforms:

* pitch shift ±1–3%
* time stretch ±2–5%
* attack/decay envelope variation
* transient softening/sharpening
* EQ/spectral tilt
* small resonant filter changes
* microtiming/granular jitter
* low-level noise/body variation

All transforms must be reproducible from seed.

Keep variations close to the original identity. The result should sound like another take of the same sound, not a different sound.

⸻

Quality Filtering

Reject candidates with:

* clipping
* too much silence
* large loudness mismatch
* extreme duration change
* excessive spectral distance from source
* obvious artefacts when detectable

Prefer conservative output over weird output.

⸻

Baseline Comparison

The POC must include three preview modes:

A: same source sample repeated
B: naive pitch/volume randomization
C: generated variation pack

Main success criterion:

C should feel less repetitive than B while preserving sound identity.

⸻

CLI

Example:

python cli.py input/footstep_*.wav \
  --pack-name footstep_wood \
  --category footstep \
  --num 20 \
  --amount 0.35 \
  --seed 42 \
  --out exports/footstep_wood

⸻

Gradio UI

Minimum UI:

* upload 1–10 WAV files
* choose category
* set number of outputs
* set variation amount
* set seed
* generate pack
* preview original and variations
* run repetition test A/B/C
* download/export pack

⸻

Export Format

Export Unity-friendly plain files:

exports/
└── footstep_wood/
    ├── footstep_wood_var_001.wav
    ├── footstep_wood_var_002.wav
    ├── ...
    └── variation_pack.json

variation_pack.json is the future Unity contract:

{
  "schema_version": "0.1",
  "pack_name": "footstep_wood",
  "category": "footstep",
  "generation_mode": "baked_wav",
  "source_files": ["footstep_wood_01.wav"],
  "files": [
    {
      "path": "footstep_wood_var_001.wav",
      "duration_ms": 284,
      "recommended_weight": 1.0
    }
  ],
  "playback": {
    "mode": "random_no_repeat",
    "max_recent_history": 3,
    "volume_jitter": [0.96, 1.04],
    "pitch_jitter": [0.98, 1.02]
  }
}

⸻

Success Criteria

The POC is successful if:

1. It runs locally on a MacBook.
2. It accepts 1–10 short WAV files.
3. It exports 20 usable WAV variations.
4. The generated pack sounds less repetitive than naive pitch/volume randomization.
5. The output can be manually imported into Unity as normal WAV files.
6. The metadata is structured enough for a future Unity importer.

⸻

Product Principle

Build this:

Local WAV-to-variation baker for game audio assets.

Do not build this yet:

AI sound generator
Unity runtime audio engine
Text-to-audio tool
Realtime neural audio system