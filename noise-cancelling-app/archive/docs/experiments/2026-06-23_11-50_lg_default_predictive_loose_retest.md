# Experiment: LG default predictive-loose retest

## Status
- `done`
- Start time: 2026-06-23 11:50 UTC

## Purpose
Recheck the strongest saved LG `predictive-loose` family on current hardware.

## Hypothesis
The older loose family might still be the best live seed for absolute quieting.

## Control
- Canonical LG default-source hold benchmark.

## Variable
- Candidate hold profile with `relock_rounds=2`, `predictive_track=true`, and loose predictive steps.

## Primary Metric
- Mean absolute source-only reduction over five rounds.

## Stop Condition
- Stop after one five-round live benchmark.

## Setup
- Device(s): `JBL Flip 5`, `MacBook Pro Speakers`
- Signal type: LG default-source hold benchmark
- Control path: `scripts/run_lg_default_hold_margin_benchmark.py`

## Run Command
```bash
./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --output-dir runs/lg_default_hold_margin_benchmark_retest \
  --repeats 5 \
  --candidate-final-hold-relock-rounds 2 \
  --candidate-final-hold-lock-amplitude-step 0.0025 \
  --candidate-final-hold-lock-phase-step-deg 2 \
  --candidate-final-hold-predictive-track \
  --candidate-final-hold-predictive-horizon-sec 0.2 \
  --candidate-final-hold-predictive-amplitude-step 0.004 \
  --candidate-final-hold-predictive-min-confidence-db 0.25 \
  --candidate-final-hold-anti-floor 0.018
```

## Results
- Candidate mean final-hold reduction was `0.57 dB`.
- Canonical mean final-hold reduction was `0.57 dB`.
- Mean candidate-minus-canonical gain was `0.00 dB`.
- No round beat source-only baseline on the absolute metric.
- The candidate failed the reduction gate in four of five rounds.

## Decision
- `confirm_failed`

## Conclusion
The strongest saved loose family still does not produce meaningful absolute quieting on this hardware.

