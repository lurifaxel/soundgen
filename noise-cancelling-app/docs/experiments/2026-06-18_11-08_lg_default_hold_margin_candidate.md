# Experiment: LG default-source hold-margin candidate

## Status
- `failed`
- Start time: 2026-06-18:11-08-00
- End time: 2026-06-18:12-11-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s
- phase 2: candidate benchmark run completed, follow-up candidate pending
- phase 3: predictive candidate run pending
- phase 4: predictive candidate with relock pending
- phase 5: conservative predictive candidate pending
- phase 6: tighter conservative predictive candidate pending

## Purpose
Test whether a tighter final-hold relock profile can lift the LG `default` benchmark by a measurable margin.

## Hypothesis
If the candidate uses more final-hold relock rounds with smaller adjustment steps, then the long-hold reduction will improve versus the canonical benchmark, because the controller can correct drift more often without overshooting.

## Control
- Same LG `default` source.
- Same 180 Hz geometry.
- Same repeatable report schema.
- Same canonical comparator path.

## Variable
- Final-hold relock rounds.
- Final-hold lock amplitude step.
- Final-hold lock phase step.

## Primary Metric
- Candidate minus canonical final-hold reduction mean in dB.

## Stop Condition
- Stop if the candidate fails to beat the canonical benchmark by at least `0.5 dB`.
- Stop if the benchmark report schema changes.
- Stop if the canonical baseline regresses.

## Setup
- LG H870 `default` source path.
- JBL Flip 5 source output.
- MacBook Pro Speakers anti output.
- 180 Hz source tone.
- Canonical benchmark comparator.
- Commit hash: `fb4c4b5`
- Hardware check: use the current LG phone chain and the same Mac audio devices as the accepted benchmark.

## Setup Command
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --candidate-final-hold-relock-rounds 4 --candidate-final-hold-lock-amplitude-step 0.002 --candidate-final-hold-lock-phase-step-deg 1.5`
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --candidate-final-hold-predictive-track`
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --candidate-final-hold-predictive-track --candidate-final-hold-relock-rounds 2`
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --candidate-final-hold-predictive-track --candidate-final-hold-relock-rounds 1 --candidate-final-hold-predictive-horizon-sec 0.1 --candidate-final-hold-predictive-amplitude-step 0.0025 --candidate-final-hold-predictive-min-confidence-db 4.5`
- `./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --candidate-final-hold-predictive-track --candidate-final-hold-relock-rounds 1 --candidate-final-hold-predictive-horizon-sec 0.05 --candidate-final-hold-predictive-amplitude-step 0.0015 --candidate-final-hold-predictive-min-confidence-db 8.0`

## Procedure
1. Verify the LG phone path is still available.
2. Run the candidate benchmark.
3. Compare candidate and canonical long-hold reduction.
4. Decide whether the candidate clears the margin target.

## Expected Failure Mode
- More relock activity does not improve the end-of-hold reduction enough.

## Artifacts
- `runs/lg_default_hold_margin_benchmark/.../summary.json`
- `runs/lg_default_hold_margin_benchmark/.../report.json`

## Results
- First candidate run did not beat the canonical benchmark.
- The more aggressive relock profile improved one round, but the aggregate candidate mean stayed below canonical.
- The default relock profile also underperformed canonical.
- Predictive track without relock underperformed canonical.
- Predictive track with relock was still too volatile.
- Conservative predictive track was close on mean but still too volatile.
- The tightest conservative predictive run finished with `candidate_final_hold_reduction_mean_db.mean = -0.14151600856225835` and `canonical_final_hold_reduction_mean_db.mean = 0.04797553518677707`.
- The best single candidate round reached `1.633180643627405 dB`, but the three-round aggregate still missed the `0.5 dB` improvement target.

## Decision
- `discard`

## Conclusion
- The blocker is volatility in the final-hold window, not command schema or missing harness plumbing.
- Predictive tracking can produce strong single rounds, but not a stable three-round gain yet.

## Next Step
- Run a small parameter sweep or revisit the benchmark metric before spending more time on manual tuning.

## Notes
- The candidate only changes final-hold relock behavior.
- The last predictive sweep showed one strong round and two weak rounds.
