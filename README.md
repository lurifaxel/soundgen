# SoundGen Experiments

[![tests](https://github.com/lurifaxel/soundgen/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/lurifaxel/soundgen/actions/workflows/tests.yml)

SoundGen is a collection of audio experiments exploring tools for game sound creation and noise cancellation.

## How it works

The Audio Variation Generator takes source sounds through a reproducible DSP pipeline, checks
the results, and exports variation packs for Unity. Its Unity editor extension connects that
workflow to a game project. The separate Noise Cancelling App explores measurable cancellation
with a Mac audio prototype, a phone sound source, and repeatable experiment scripts.

## Projects

### 1. Audio Variation Generator
A local Python-based tool plus a native Unity package that turns 1–10 short WAV files (footsteps, impacts, etc.) into a game-ready variation pack.
- **Python Backend**: [audio-variation-generator/README.md](./audio-variation-generator/README.md)
- **Unity Package**: [audio-variation-generator/unity-plugin/com.variations.generator/README.md](./audio-variation-generator/unity-plugin/com.variations.generator/README.md)

### 2. Noise Cancelling App
[noise-cancelling-app/README.md](./noise-cancelling-app/README.md) - Real-time active noise cancellation (ANC) experiments.

## Instructions
Each project directory contains a `README.md` describing the purpose and a way to get started.

## Copyright and use

Copyright © 2026 Axel Norell. All rights reserved. This repository is shared publicly for viewing and evaluation. No permission is granted to use, copy, modify, distribute, or create derivative works from its contents.
