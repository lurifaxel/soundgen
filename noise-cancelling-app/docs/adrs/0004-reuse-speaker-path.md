# 0004: Optionally reuse a measured speaker path

Status: accepted as an option. Date: 2026-12-22. Extends [0003](0003-several-unknown-tones.md).

## Context

Probing each new tone takes time and plays a tone louder than a quiet noise needs.

## Decision

- `run_quiet.py --mode reuse` measures the anti speaker's path at a spread of frequencies before
  starting, each in both phases so steady room noise cancels out (`noise_cancelling/solve/path_model.py`).
- A new tone is solved from the interpolated path, then re-solved from what that attempt did.
- If that fails, the controller probes as before. `--mode probe` remains the default.

## Consequences

- About 35 s of measurement per run. It is not saved between runs: the audio streams restart.
- Nothing may move, and a restart of the phone microphone invalidates it (the controller then probes).
- On the rig it saved about a second, less than hoped. See the experiment note of 2026-12-22.
