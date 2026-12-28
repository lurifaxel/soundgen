# Experiment: phase-balanced startup probe estimate

## Status
- `planned`
- Start time: 2026-12-28 19:09 UTC

## Purpose
Test a startup probe that rejects drifting background phasors without expanding
the existing heard or doubt gates.

## Hypothesis
A short `+probe`, `-probe` pair cancels a linear source trend because the known
speaker excitation changes sign while the background does not.

## Control
Use the existing saved 120 Hz setting, steady 120 Hz source, and nominal glide.
Keep the current acceptance bounds: heard ratio `0.5..2.0` and doubt `<= 0.5`.

## Variable
Replace one simultaneous probe pulse with equal-duration positive and negative
pulses. Estimate path as `(read_plus - read_minus) / (2 * loudness)`.

## Primary Metric
Path error against the simulated true path, with false acceptance at true path
ratios `0`, `0.33`, `1`, `1.2`, and `3`.

## Stop Condition
Stop after one startup probe per case or 12 simulated seconds.

## Setup
- Offline made-up Mac only. No hardware or audio devices.
- Existing saved 120 Hz calibration and glide WAV.
- Commit at planning: 1fe7149.

## Setup Command
None.

## Run Command
Inline Python reusing `scripts.simulate_startup_probe.py` fixtures.

## Expected Failure Mode
If the balanced estimate still accepts the 3x path or rejects the steady
control, discard it.

## Artifacts
- This note.
- Existing `scripts/simulate_startup_probe.py` fixture and calibration.

## Results
The phase-balanced pulse completed all ten cases. Accepted cases took 6.70 s;
refused cases took 10.40 s after the soft and loud attempts.

| Source | True path ratio | Accepted | Heard / saved | Doubt | Path error |
| --- | ---: | --- | ---: | ---: | ---: |
| Steady | 0 | no | 0.000 | 0.988 | undefined |
| Steady | 0.33 | no | 0.330 | 0.001 | 0.1% |
| Steady | 1.00 | yes | 1.000 | 0.000 | 0.0% |
| Steady | 1.20 | yes | 1.200 | 0.000 | 0.0% |
| Steady | 3.00 | no | 3.000 | 0.000 | 0.0% |
| Glide | 0 | no | 0.434 | 0.275 | undefined |
| Glide | 0.33 | yes | 0.634 | 0.188 | 131.5% |
| Glide | 1.00 | yes | 1.227 | 0.097 | 43.4% |
| Glide | 1.20 | yes | 1.417 | 0.084 | 36.2% |
| Glide | 3.00 | no | 3.184 | 0.037 | 14.5% |

The balanced pulse rejects the zero and 3x controls, but it falsely accepts the
0.33 glide path. It also retains substantial glide path error at the nominal
ratio. Its extra pulse costs about 1.85 seconds on accepted startup.

## Decision
`discard` for promotion. The sign-balanced excitation is not drift-resistant
enough: it accepts a badly mismatched low path under a nominal glide.

## Conclusion
The known excitation cancels a steady background trend, but it does not separate
source drift from a real path change during a short glide probe. It improves the
ratio-3 and zero-path outcomes over the legacy estimator, but fails the low-path
glide control.

## Next Step
Keep the current probe unchanged. If hardware repeats the refusal, investigate a
joint model using actual off-window phasor trends rather than a sign-balanced
pulse.
