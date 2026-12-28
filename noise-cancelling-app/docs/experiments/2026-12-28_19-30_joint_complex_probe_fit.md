# Experiment: joint complex startup probe fit

## Status
- `planned`
- Start time: 2026-12-28 19:30 UTC

## Purpose
Separate source phase evolution from speaker response during a saved probe.

## Hypothesis
A local complex background fit from off half-windows will remove glide bias
better than a single off-window, while preserving the steady control.

## Control
Use the saved 120 Hz calibration, unchanged heard ratio `0.5..2.0`, and doubt
gate `0.5`. Compare steady and glide sources at relative phases 0, 90, 180, and
270 degrees.

## Variable
Read two off halves before and two off halves after the known probe. Fit phase
and log magnitude against actual half-window midpoints. Subtract the fitted
background from the two on halves, then divide by known excitation.

## Primary Metric
False acceptance and path error at true path ratios `0`, `0.33`, `1.2`, and `3`.

## Stop Condition
Stop after one fit per case or 12 simulated seconds.

## Setup
- Offline made-up Mac only. No hardware or audio devices.
- Existing saved 120 Hz calibration and glide WAV.
- Commit at planning: c77898a.

## Setup Command
None.

## Run Command
```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python - <<'PY'
```

The inline runner reused `calibration`, `pair`, `speaker_ways`, `source`, and
`DELAY` from `scripts.simulate_startup_probe.py`. It used
`rehearse_live.made_up`, `follow.reading`, and `Live._probed`, with a patched
`live.probe` that read four off halves and two on halves at actual sample
midpoints. It swept phases 0, 90, 180, and 270 degrees.

## Expected Failure Mode
If the fit still accepts the 0.33 glide path, it does not separate source drift
from speaker response well enough for promotion.

## Artifacts
- This note.
- Existing simulation fixture and saved calibration.

## Results
The fit completed four relative phases for each source and path ratio. Accepted
cases took 6.70 s. Refused cases took 10.40 s after both attempts.

| Source | Ratio | Accepted phases | Heard range | Path error range |
| --- | ---: | ---: | ---: | ---: |
| Steady | 0 | 0/4 | 0.003 to 0.005 | undefined |
| Steady | 0.33 | 0/4 | 0.327 to 0.332 | 0.9% to 1.4% |
| Steady | 1.20 | 4/4 | 1.197 to 1.202 | 0.2% to 0.4% |
| Steady | 3.00 | 0/4 | 2.997 to 3.002 | 0.1% to 0.2% |
| Glide | 0 | 0/4 | 2.866 to 2.880 | undefined |
| Glide | 0.33 | 0/4 | 2.586 to 3.170 | 869% to 873% |
| Glide | 1.20 | 1/4 | 1.926 to 3.964 | 239% to 240% |
| Glide | 3.00 | 2/4 | 1.532 to 5.677 | 95.5% to 96.0% |

The steady controls behave correctly. The glide fit is unstable and produces
large false path estimates. It accepts both some nominally mismatched and some
3x glide cases, so it fails the false-acceptance requirement.

## Decision
`discard` for promotion. The first joint fit does not separate source phase
evolution from the saved speaker response under the existing startup state.

## Conclusion
Fitting phase and log magnitude from four off halves is insufficient here. In
this startup fixture the target tone has no command before probing: `Live._path`
is unknown, so `_set` leaves its command zero. The probe callback therefore
receives `playing=[]`; the off windows do not include target-command leakage.
The fitted glide background still fails to predict the on windows reliably.
Other tones could be present in a multi-tone startup, but that was not tested.

## Next Step
Keep production unchanged. Any future fit must validate its off-window phase
model against the target-absent startup, then account for other known tones.
