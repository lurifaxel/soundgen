# Experiment: startup probe phase sweep

## Status
- `planned`. Started 2026-12-28 14:11 UTC.

## Purpose
Test whether the glide biases the saved-setting startup probe.

## Hypothesis
A drifting source changes the background phasor during the probe and biases the path estimate.

## Control
Use a steady 120 Hz source with the same level and calibration.

## Variable
Sweep source offsets of 6, 9 and 12 seconds and four relative phases.
Add one 20% path mismatch case to distinguish calibration mismatch.

## Primary Metric
Record probe acceptance and actual path error for each attempt.

## Stop Condition
Stop after the first startup probe or 12 simulated seconds per case.

## Setup
- Offline simulated Mac only. No hardware or audio devices.
- Use the existing glide WAV and the saved 120 Hz calibration from the failed run.
- Scale the source to 0.00228 peak and model the saved speaker path and split.
- Checkout at planning: 4dc4665.

## Setup Command
None.

## Run Command
```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_startup_probe
```

## Artifacts
- `scripts/simulate_startup_probe.py` prints each attempt and path error.

## Results
The documented offline sweep completed all 25 cases in about one second.

| Source | Cases | Accepted | Doubt | Heard / saved | Path error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steady 120 Hz | 12 | 12 | 0.001 | 1.000 to 1.001 | 0.001 |
| Glide, offsets 6, 9, 12 s and four phases | 12 | 12 | 0.099 to 0.217 | 0.627 to 1.385 | 0.392 to 0.395 |
| Glide, 20% path mismatch | 1 | 1 | 0.118 | 1.156 | 0.326 |

Every accepted case stopped after one probe at 4.85 simulated seconds. The glide
cases produced large path errors, but remained inside the current acceptance gate:
`doubt <= 0.5` and heard ratio `0.5..2.0`. The steady control was phase and offset
invariant.

## Decision
`repeat` with a probe model that can reproduce the recorded refusal. This sweep
shows glide bias can pass the current gate, but does not explain the recorded
`doubt=0.385`, `heard=0.367` refusal.

## Conclusion
The nominal glide biases the saved probe strongly, with about 39% path error,
while the steady source is accurate. The current model predicts acceptance for
all glide phases and offsets, so it discriminates bias from steady behavior but
does not reproduce the observed refusal.

## Next Step
Add the recorded startup timing and source waveform to the simulator, then test
whether the pre/during subtraction and 1.04 s settle produce the refusal.

## Follow-up: off/on/off midpoint comparison

The raw hardware report confirms `doubt=0.367` and heard ratio `0.385`.
The existing probe uses the pre-window as its baseline. A silent offline A/B
added an off-window after the probe, waited the same 1.04 s settle, and used the
complex midpoint `(off_before + off_after) / 2` as the baseline.

| Probe | Steady heard | Steady error | Glide heard | Glide doubt | Glide error | Startup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Existing | 1.000 to 1.001 | 0.1% | 0.627 to 1.385 | 0.099 to 0.217 | 39.2 to 39.5% | 4.85 s |
| Midpoint | 1.000 | 0% | 0.762 to 1.239 | 0.110 to 0.180 | 23.9 to 24.0% | 6.70 s |

All 12 steady and all 12 glide midpoint cases passed the unchanged acceptance
gate. The weak-known, stale-path, and strong-known controls also stayed inside
the gate, but needed 6.7 to 10.4 s startup because of the extra off reading.

This does not reproduce the recorded refusal. The extra reading is not available
from the failed soft attempt, because that attempt ended before an off-after
window. The minimal safe integration candidate is therefore the current loud
retry followed by one off-after reading, subject to a timing test.

## Follow-up: refusal falsification and bracket controls

The existing loud retry was compared without changing any gates. The true path
was scaled against the saved path, while the saved size stayed unchanged.

| True path ratio | Soft attempt | Loud retry | Probed | Fallback result | Elapsed |
| ---: | --- | --- | --- | --- | ---: |
| 0.33 | heard 0.437, doubt 0.311 | heard 0.350, doubt 0.292 | no | full test unsure | 42.95 s |
| 1.00, nominal glide | heard 0.969, doubt 0.141 | not needed | yes | not run | 4.85 s |
| 3.00 | heard 2.917, doubt 0.047 | heard 1.618, doubt 0.063 | yes | not run | 6.70 s |

The low bracket refuses both probe attempts and reaches a full-test unsure state.
The high bracket is rescued by the loud retry, which falls inside the unchanged
heard gate. This is expected behavior, not a threshold expansion.

Increasing source frequency jitter produced refusals without path scaling. A
0.2 Hz peak deviation gave soft heard 6.258, doubt 0.142, then loud heard 0.992,
doubt 1.064, and full-test unsure. A 0.5 Hz deviation also ended unsure. A 1 Hz
deviation eventually passed the full test after 43.95 s, despite probe refusal.

Shortest-arc phase plus linear magnitude interpolation changed glide heard ratios
by at most 0.03 versus complex interpolation. It does not explain the 24% error.

## Final falsification: legacy versus bracketed retry

The ratio-3 case is a false acceptance under the legacy estimator. Its soft
attempt heard `2.917`, then the loud retry heard `1.618`, so `_probed` returned
true. The unchanged heard gate therefore accepted a path three times the saved
path.

A bracketed estimator using an off-after baseline rejected ratio 3 on both soft
and loud attempts. It also rejected a true zero path. The glide off-after window
changed by 18.9% and the following off window by 47.2%, showing that it is not a
clean baseline for this drifting source. A steady source's off windows changed
by only 0.03%.

Decision: reject midpoint interpolation for promotion. It prevents the ratio-3
false acceptance in this simulation, but its extra off window is itself biased
by the glide and does not reproduce the hardware refusal reliably.
