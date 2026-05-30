# Sound Variation Algorithms Research Summary

For the Unity Audio Variation Generator plugin, we need algorithms that are fast, reproducible (seed-based), and preserve the identity of the source sound. Based on our requirements, the following openly available libraries and algorithms are the best fit:

## 1. Audiomentations
- **Description**: A Python library for audio data augmentation, inspired by albumentations.
- **Key Features**:
  - Supports many DSP transforms: PitchShift, TimeStretch, AddGaussianNoise, Shift, RoomSimulator, etc.
  - Highly configurable and supports seed-based reproducibility.
  - Built for CPU, making it compatible with local development environments.
- **Applicability**: Excellent for generating variations of one-shot sounds like footsteps and impacts.

## 2. Spotify's Pedalboard
- **Description**: A high-performance Python library for working with audio, using JUCE under the hood.
- **Key Features**:
  - Extremely fast (up to 300x faster than some alternatives).
  - Provides studio-quality effects: Reverb, Compressor, Chorus, Distortion, EQ.
  - Supports VST3 and Audio Unit plugins, which could be useful for advanced users.
- **Applicability**: Best for high-quality, efficient processing and applying complex effect chains.

## 3. Recommended DSP Techniques for One-Shot Variations
Based on the POC spec, we will focus on:
- **Pitch Shifting (±1–3%)**: Subtle changes to make each footstep unique.
- **Time Stretching (±2–5%)**: Minor duration adjustments.
- **Envelope Variation**: Adjusting attack and decay to change the "feel" of impacts.
- **EQ/Spectral Tilt**: Slight tone adjustments.
- **Transient Shaping**: Sharpening or softening the initial hit.
- **Micro-timing/Granular Jitter**: Small variations in start time or internal grain structure.

## 4. Evaluation Strategy
We will implement a pipeline that uses both `audiomentations` and `pedalboard` to generate variations. We will evaluate them against:
- **Mode A**: Simple repetition (baseline).
- **Mode B**: Naive pitch/volume randomization (current industry standard for basic randomization).
- **Mode C**: Our generated variations (proposed solution).

The goal is for Mode C to feel more natural and less repetitive than Mode B.
