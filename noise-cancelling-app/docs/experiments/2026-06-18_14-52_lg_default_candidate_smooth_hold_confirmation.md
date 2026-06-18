# Experiment: LG default-source candidate smooth hold confirmation

## Status
- `done`
- Start time: 2026-06-18:14-52-00
- End time:   2026-06-18:15-02-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 10 min 0 s

## Purpose
Check whether the new candidate transition smoother reduces the remaining final-hold instability without giving up the benchmark gain.

## Hypothesis
If the final-hold candidate updates are low-pass blended instead of snapping, then the 3-round candidate benchmark will keep its gain while improving per-round stability, because the audible pulses came from abrupt candidate changes.

## Control
- Same LG `default` source.
- Same 180 Hz geometry.
- Same canonical benchmark wrapper.
- Same candidate preset.

## Variable
- Final-hold candidate transition smoothing in the live predictive tracker.

## Primary Metric
- Candidate minus canonical final-hold reduction mean in dB, plus `candidate_all_success_gates_ok`.

## Stop Condition
- Stop after the 3-round benchmark completes.
- Abort if the benchmark schema regresses.
- Abort if prep fails twice before the run starts.

## Setup
- Device(s): LG H870, JBL Flip 5 source, MacBook Pro Speakers anti output.
- Signal type: 180 Hz tone.
- Control path: canonical LG hold-margin benchmark.
- Important parameters: `--repeats 3`, `--candidate-final-hold-relock-rounds 2`, `--candidate-final-hold-lock-amplitude-step 0.0025`, `--candidate-final-hold-lock-phase-step-deg 2.0`, `--candidate-final-hold-predictive-track`, `--candidate-final-hold-predictive-horizon-sec 0.2`, `--candidate-final-hold-predictive-amplitude-step 0.004`, `--candidate-final-hold-predictive-min-confidence-db 0.25`, `--candidate-final-hold-anti-floor 0.018`
- Source settings: JBL Flip 5, current physical volume unchanged, generated source level from the baseline wrapper.
- Anti-noise settings: MacBook Pro Speakers, current Mac system volume unchanged from the baseline wrapper.
- Commit hash: `ea09cf9`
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
The candidate still holds the aggregate gain but remains too unstable to pass all three rounds.

## Artifacts
- `runs/lg_default_hold_margin_benchmark/.../summary.json`
- `runs/lg_default_hold_margin_benchmark/.../report.json`

## Results
- Run directory: `runs/lg_default_hold_margin_benchmark/20260618-145219_lg_default_hold_margin_benchmark`
- Canonical mean final-hold reduction: `-1.112548221708882 dB`
- Candidate mean final-hold reduction: `-2.7388534186767424 dB`
- Candidate minus canonical mean: `-1.6263051969678604 dB`
- Positive candidate rounds: `0 / 3`
- Positive canonical rounds: `1 / 3`
- Benchmark status: `passes_benchmark = false`, `passes_stronger_target = false`
- Stability status: `candidate_all_success_gates_ok = false`

## Decision
- `discard`

## Conclusion
The low-pass candidate transition made the live hold worse, so the smoother is too blunt for this geometry.

## Next Step
Back off the smoothing change and try a smaller, more selective stabilization rule for final-hold updates.

## Notes
This run uses the same `predictive-loose` preset as the prior confirmation, but the candidate updates are now blended before being applied to the live anti-tone state.
