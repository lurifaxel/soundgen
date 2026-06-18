# Experiment: LG default-source predictive-loose confirmation

## Status
- `done`
- Start time: 2026-06-18:14-30-00
- End time:   2026-06-18:14-37-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 7 min 0 s

## Purpose
Check whether the current best LG hold candidate stays ahead of the canonical benchmark when rerun as a three-round confirmation.

## Hypothesis
If the `predictive-loose` hold profile is rerun against the canonical comparator, then the mean final-hold gain will stay positive and remain above the `0.5 dB` benchmark threshold, because it was the strongest sweep result so far.

## Control
- Same LG `default` source.
- Same 180 Hz geometry.
- Same canonical benchmark wrapper.
- Same report schema.

## Variable
- Candidate final-hold predictive tracking and relock behavior from the `predictive-loose` preset.

## Primary Metric
- Candidate minus canonical final-hold reduction mean in dB.

## Stop Condition
- Stop after the three-round confirmation completes.
- Abort if the benchmark schema regresses.
- Abort if prep fails twice before the run starts.

## Setup
- Device(s): LG H870, JBL Flip 5 source, MacBook Pro Speakers anti output.
- Signal type: 180 Hz tone.
- Control path: canonical LG hold-margin benchmark.
- Important parameters: `--repeats 3`, `--candidate-final-hold-relock-rounds 2`, `--candidate-final-hold-lock-amplitude-step 0.0025`, `--candidate-final-hold-lock-phase-step-deg 2.0`, `--candidate-final-hold-predictive-track`, `--candidate-final-hold-predictive-horizon-sec 0.2`, `--candidate-final-hold-predictive-amplitude-step 0.004`, `--candidate-final-hold-predictive-min-confidence-db 0.25`, `--candidate-final-hold-anti-floor 0.018`
- Source settings: JBL Flip 5, current physical volume unchanged, generated source level from the baseline wrapper.
- Anti-noise settings: MacBook Pro Speakers, current Mac system volume unchanged from the baseline wrapper.
- Commit hash: `6d12357`
- Hardware check: phone testbed already connected and reused for the benchmark path.

## Setup Command
None beyond the benchmark wrapper's deterministic prep.

## Run Command
`./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --repeats 3 --candidate-final-hold-relock-rounds 2 --candidate-final-hold-lock-amplitude-step 0.0025 --candidate-final-hold-lock-phase-step-deg 2.0 --candidate-final-hold-predictive-track --candidate-final-hold-predictive-horizon-sec 0.2 --candidate-final-hold-predictive-amplitude-step 0.004 --candidate-final-hold-predictive-min-confidence-db 0.25 --candidate-final-hold-anti-floor 0.018`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The candidate still fails to beat canonical consistently, which means the hold cadence is still too volatile.

## Artifacts
- `runs/lg_default_hold_margin_benchmark/.../summary.json`
- `runs/lg_default_hold_margin_benchmark/.../report.json`

## Results
- Run directory: `runs/lg_default_hold_margin_benchmark/20260618-143152_lg_default_hold_margin_benchmark`
- Canonical mean final-hold reduction: `-3.4341956310818773 dB`
- Candidate mean final-hold reduction: `0.28222272508323226 dB`
- Candidate minus canonical mean: `3.7164183561651094 dB`
- Positive candidate rounds: `2 / 3`
- Positive canonical rounds: `0 / 3`
- Benchmark status: `passes_benchmark = true`, `passes_stronger_target = true`
- Stability status: `candidate_all_success_gates_ok = false`

## Decision
- `tune`

## Conclusion
The current best candidate still beats the canonical comparator on aggregate, but the per-round control state is not stable enough to call it finished.

## Next Step
Tighten the final-hold transition rule again, then rerun the same 3-round benchmark.

## Notes
The best prior sweep result was `predictive-loose`, with a mean candidate-minus-canonical gain of about `0.67 dB`.
