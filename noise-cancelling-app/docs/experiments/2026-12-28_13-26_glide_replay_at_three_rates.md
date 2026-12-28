# Experiment: glide replay at three rates

## Status
- `done`. Start time: 2026-12-28 13:26:16 UTC.

## Purpose
Check the latest pitch and path changes against the real Mac's modeled delay.

## Hypothesis
The nominal and threefold glides should stay quieter at the modeled ears.

## Control
The saved setting and 0.94 s speaker delay match the previous glide replay.

## Variable
Compare 0.2 and 0.6 Hz per minute, then add a 90 degree timing swing to nominal drift.

## Primary Metric
Median and worst four-second residual in dB after 14 s. Lower is better.

## Stop Condition
Stop on a controller stop or unexpected replay failure.

## Setup
- Simulated Mac and ears only. No audio devices or hardware.
- 120 Hz, 0.0028 signal, 45 s, saved setting, 0.94 s delay.
- Commit: a9d580de9d3170d85fa0e8980019d0357108eb1e.

## Setup Command
None.

## Run Command
From `noise-cancelling-app/`:

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide
```

## Artifacts
- `scripts/simulate_glide.py` reproduces the replay.

## Results
- Nominal glide: median -8.4 dB, worst -8.4 dB.
- Threefold glide: median -9.1 dB, worst -8.7 dB.
- Nominal glide with a 90 degree swing every 10 s: median +1.5 dB, worst +4.5 dB.
- All runs had zero path updates and no controller stop.

The surprising ordering prompted a steady baseline and nominal repeat. The baseline read -16.4 dB.
The nominal repeat read -8.4 dB. The values measure residual against the saved setting at modeled ears.

From `noise-cancelling-app/`:

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -c 'from scripts.simulate_glide import replay; print("steady", replay(0, 0), flush=True); print("nominal repeat", replay(0.2, 0), flush=True)'
```

## Decision
`tune`. Keep the faster pitch following for slow glides. Investigate rapid timing changes before claiming robust tracking.

## Conclusion
The modeled nominal and faster glides remain quieter. A 90 degree swing can make the modeled ears louder.
The controller did not stop in this case. This simulation cannot establish a real-room safety outcome.

## Next Step
Check tracking and the growth guard under a timing swing before a hardware trial.

## Status time
End time: 2026-12-28 13:26:45 UTC.
