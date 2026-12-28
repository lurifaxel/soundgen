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
