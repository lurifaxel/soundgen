# Research Summary: Audio Variation Algorithms for Game Audio

To meet the goal of creating high-quality, game-ready audio variations from a small set of source samples, several openly available libraries and algorithms were evaluated. The focus was on Mac-compatibility, offline processing, and suitability for short one-shot sounds (footsteps, impacts, UI clicks).

## Recommended Libraries

### 1. Pedalboard (by Spotify)
- **Strengths:** High-performance, studio-quality audio effects. It allows for complex chains of effects including Reverb, Compression, EQ, Distortion, and Chorus. It also supports loading VST3 and Audio Unit plugins.
- **Use Case for POC:** Ideal for "spectral tilt", "EQ changes", and "small resonant filter changes" mentioned in the spec. Its "PitchShift" and "TimeStretch" implementations are robust and high-quality.
- **Integration:** Excellent Python bindings, very fast.

### 2. Audiomentations
- **Strengths:** Specifically designed for audio data augmentation. It has a very clean `Compose` API (inspired by `albumentations`).
- **Use Case for POC:** Great for "microtiming/granular jitter", "low-level noise/body variation", and randomizing "attack/decay envelopes". It handles random distributions for parameters natively.
- **Integration:** Easy to use, integrates well with `numpy`.

### 3. Librosa
- **Strengths:** The industry standard for audio analysis.
- **Use Case for POC:** Essential for the "Analyze" phase of the pipeline. It can be used to calculate spectral centroids, loudness (RMS), and duration to ensure variations stay close to the original's identity.
- **Integration:** Pure Python, very flexible.

## Proposed Algorithm Strategy

The POC will use a hybrid approach:
1. **Analysis:** Use `librosa` and `scipy` to profile the source sounds (loudness, spectral signature).
2. **Variation Engine:**
   - Use `pedalboard` for high-quality DSP (EQ, Reverb, Pitch).
   - Use `audiomentations` for stochastic variations (jitter, noise, envelopes).
3. **Quality Control:** Use `librosa` to compare the generated variation against the source to reject "too weird" outputs (excessive spectral distance).
4. **Reproducibility:** All random seeds will be strictly managed to ensure the variation pack is reproducible as per the spec.

## Applicability to Unity
These libraries produce standard WAV files and metadata. The "baked" approach (offline generation) avoids the complexity of running Python or complex DSP at runtime in Unity, making it perfectly applicable for a Unity Marketplace plugin that focuses on asset generation.
