# Experiment: offline local-secondary surrogate validation

## Status

`done`. Completed 2026-12-28 19:20 UTC. No hardware or network audio was used.

## Purpose

Bound a local synthetic auxiliary tone while Steep continues unchanged. This tests the timing and dose
before any live run.

## Design

`scripts/simulate_local_secondary_validation.py` compares steady and glide primary-only controls with
glide plus a synthetic 93 or 107 Hz tone. The primary is 0.0028 FS. The secondary is 0.000175 FS,
the midpoint of the measured 0.00015 to 0.0002 FS range, or 0.0625 of the primary.
This is a calibrated amplitude ratio, not a speaker-volume cap.

The secondary starts at controller time 13 s. The two-round full speaker test is expected to run near
28.85 to 41.90 s. The replay uses a 48 s hard limit and stops at 46.9 s before the limit.

## Command

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_local_secondary_validation --secondary-hz 93
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_local_secondary_validation --secondary-hz 107
```

## Results

Both frequencies produced the same test timing. Controls had only the 3.00 to 4.85 s startup test.
The glide-secondary case produced a full test from 28.85 to 41.90 s, then a 42 to 46 s post-test window.

| Case | 12 to 16 s | 29 to 42 s | 42 to 46 s |
| --- | ---: | ---: | ---: |
| steady control | -6.95 dB | -6.95 dB | -6.95 dB |
| glide control | -6.83 dB | -6.82 dB | -6.82 dB |
| glide + 93 Hz | -6.83 dB | -6.78 dB | -6.78 dB |
| glide + 107 Hz | -6.83 dB | -6.78 dB | -6.79 dB |

The primary-only control injects no 93 Hz component, so 107 Hz remains a useful alternate candidate if
the live room already contains an uncontrolled 93 Hz tone. Neither surrogate caused a controller stop.

## Cleanup and decision

The harness uses mocked speaker-test judging, no subprocesses, no audio devices, and a bounded simulated
clock. It passed Ruff, complexipy, and `git diff --check`. The surrogate does not justify hardware actuation:
the live run still needs approval, a measured auxiliary path, growth guard, and verified rollback.
