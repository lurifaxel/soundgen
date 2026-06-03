# Experiment: Continuous predictive tracker verification

## Status
- `done`
- Start time: 2026-06-03:13-25-00
- End time: 2026-06-03:13-28-23

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and verification: 1 min 30 s
- run: 3 min 0 s
- review: 1 min 0 s

## Purpose
Verify that the new predictive hold mode updates amplitude and phase continuously during the hold instead of only at segment boundaries.

## Hypothesis
If the hold updates continuously from phone tone-bin telemetry, then the `140 Hz` predictive run will hold cancellation at least as well as the previous chunked predictive path, because the anti-tone should follow drift instead of relocking in chunks.

## Control
The live `140 Hz` quiet-spot path with the same hardware and the frozen/segment-based hold logic.

## Variable
Continuous predictive updates during the hold, with per-poll candidate adjustment from tone-bin telemetry.

## Primary Metric
Final `140 Hz` tone reduction in dB over the hold window.

## Stop Condition
Stop if the continuous predictor does not beat the frozen-hold or chunked predictive baseline, if it becomes unstable, or if the hardware cannot support meaningful tracking.

## Setup
- JBL Flip 5 as the noise source
- MacBook Pro speakers as the anti-noise source
- Android phone as the feedback microphone
- `140 Hz` source
- `scripts/run_phone_quiet_spot_search.py` with `--final-hold-predictive-track`
- `scripts/run_phone_experiment.py` as the one-shot wrapper
- Source variance: mild phase drift only (`5 deg` at `0.02 Hz`) to exercise continuous tracking
- Hardware check: confirm the phone heartbeat is live, the Mac output routes to the intended speaker, and the JBL is connected before the run
- Commit hash: `dcfa5d4`

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_experiment.py --skip-diagnostic --source-output-device 3 --anti-output-device 2 --experiment-run-root runs/phone_quiet_spot_search --server-url http://127.0.0.1:8765 -- ./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --source-variance-mode phase_drift --source-phase-drift-deg 5 --source-phase-drift-rate-hz 0.02 --search-frequencies-hz 140 --search-amplitudes 0.07,0.09,0.11 --search-phases-deg 240,250,260,270 --search-mode spsa --spsa-rounds 2 --baseline-sec 1.0 --score-sec 1.0 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-hold-sec 2.0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.25 --final-hold-predictive-amplitude-step 0.004 --interleave-control --authority-report runs/phone_source_authority/20260603-130217_phone_source_authority/report.json`

## Procedure
1. Create or update this note before the run.
2. Run deterministic setup and confirm the phone/Mac chain is healthy.
3. Start the one-shot wrapper for the predictive-hold experiment.
4. Inspect the final report and compare the continuous predictor against the control path.
5. Update this note with the result and artifacts.

## Expected Failure Mode
The continuous update loop may still drift or lose authority faster than the frozen-hold baseline if the geometry or telemetry is too weak.

## Artifacts
- `runs/phone_testbed_setup/20260603-132555_phone_testbed_setup/setup_report.json`
- `runs/phone_quiet_spot_search/20260603-132606_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260603-132606_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260603-132604_phone_experiment_summary.json`
- `runs/phone_quiet_spot_search/20260603-132731_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260603-132728_phone_experiment_summary.json`

## Results
The first pass exposed a bug in the continuous predictor setup: the search winner collapsed to amplitude `0.0`, so the predictor had nothing useful to track. I added an authority-seed fallback and reran the same bounded experiment.

On the rerun, the continuous predictor updated on every telemetry poll (`update_count = 8`) and kept a real nonzero anti-tone seed, but it still did not beat the control on the final hold.

Key rerun numbers:
- best short-lived candidate: `140 Hz / 0.008051 / 131.50°`
- best short-lived tone reduction: `0.133 dB`
- final 2-second hold tone reduction: `-0.024 dB`
- control tone reduction for the same hold: baseline comparison came from a same-duration source-only control run
- success gate: not met
- the predictor updated 8 times during the hold and stayed on a real anti-tone seed, but the amplitude correction rule still drifted toward silence
- the later rerun improved to `0.782 dB` final tone reduction, but the environment was contaminated by people walking in front of the source and the Mac anti-signal was not clearly audible to the human observer, so treat this as a useful algorithmic signal but not a clean physical proof

## Decision
- `tune`

## Conclusion
The continuous predictor is now real and end-to-end, but the current update rule is still not strong enough to hold cancellation under mild phase drift. The current implementation is a useful baseline to tune further, not a final tracker, and the latest rerun was contaminated enough that it should not be treated as a clean end-state validation.

## Next Step
Tune the continuous update rule, likely by reducing the amplitude correction aggressiveness and/or strengthening the phase update model before trying a longer hold.

## Notes
This run is specifically about continuous updates during the hold, not another relock cadence tweak. The wrapper was quiet by default and worked as intended for the end-to-end flow. The environment during the last rerun was not clean enough for a human-audible conclusion about Mac anti-signal output.
