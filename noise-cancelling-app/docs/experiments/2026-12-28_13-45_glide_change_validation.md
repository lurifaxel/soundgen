# Experiment: validate glide tracking during speaker checks

## Status

Baseline complete on 2026-12-28. Tested commit `ad3d9f2` in simulation.

## Purpose

Check that a glide correction preserves existing tracking, speaker checks, and stop behavior.
Use the simulator and rehearsed desktop workflow before any live validation.

## Run command

From `noise-cancelling-app/`:

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q tests/test_always_on.py tests/test_always_on_live.py
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q tests/rehearsal.py -n 4
```

## Results

- Always-on tests passed, 23 in 65 seconds.
- Desktop rehearsal passed, 9 in 150 seconds.

## Candidate checks

Run the same two commands against the gated phase update.
Repeat the two-round simulation with the same setup as its frozen-command baseline.

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_full_test --two-rounds
```

In the scaled-path simulation, late glide reduction with the second tone improved from 5.15 to 6.93 dB.
The 93 Hz speaker test still took 13.05 seconds. The magnitude of the 120 Hz command stayed at 0.0283 during it.
Late steady reduction with the second tone changed from 6.81 to 6.94 dB.
No controller stopped in the four cases.

The candidate passed all 24 always-on tests, including the new long secondary-test regression.
The nine desktop rehearsal tests also passed in 151 seconds. Lint reported no new findings.
