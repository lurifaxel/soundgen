# Experiment: source frequency drift hold

## Status
- `failed`
- Start time: 2026-06-03:08-58-00
- End time: 2026-06-03:08-58-56

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: ~2 min
- live hold run: ~5 min
- review and writeup: ~3 min

## Purpose
Check whether the current live `140 Hz` quiet-spot SPSA path can still hold `6 dB` for `6 s` when the JBL source frequency drifts slightly around the base tone.

## Hypothesis
If the hold mechanism is robust enough, then a small source-frequency drift around `140 Hz` will still allow the controller to maintain at least `6 dB` of reduction for `6 s` against interleaved source-only control.

## Control
The JBL Flip 5 source, MacBook anti-noise path, Android phone mic, geometry, and hold algorithm stay the same. Only the source frequency varies over time.

## Variable
Small source frequency drift only, centered on `140 Hz`.

## Primary Metric
Tone reduction at `140 Hz` during the final 6-second hold, compared against matching source-only control windows while the source frequency drifts.

## Stop Condition
Stop after one live run that clearly shows whether the current best hold mechanism can still reach `6 dB` for `6 s` under small source-frequency drift, or after the evidence shows that this drift family is no longer promising.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise, Android phone mic
- Signal type: `140 Hz` base tone with small frequency drift
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: calibration-seeded SPSA, 6-second hold, interleaved source-only control, human-audible Mac speakers
- Source settings: JBL Flip 5 at the current 5 m geometry, `--source-amplitude 0.16`, `--source-variance-mode freq_drift`, `--source-frequency-drift-hz 3`, `--source-frequency-drift-rate-hz 0.15`
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitudes in the current search range
- Commit hash: current working tree before this run
- Hardware check: confirm the Mac output is explicitly routed to `MacBook Pro Speakers` and the phone heartbeat is live before starting the run

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --source-variance-mode freq_drift \
  --source-frequency-drift-hz 3 \
  --source-frequency-drift-rate-hz 0.15 \
  --search-frequencies-hz 140 \
  --search-mode spsa \
  --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy \
  --secondary-path-report runs/20260528-200942/secondary_path_report.json \
  --confirmation-candidates 3 \
  --confirmation-repeats 2 \
  --confirmation-score-sec 1.0 \
  --final-hold-sec 6.0 \
  --final-hold-segment-sec 1.0 \
  --final-hold-relock-rounds 0 \
  --final-hold-freeze-phase \
  --interleave-control \
  --target-reduction-db 6 \
  --required-success-sec 6
```

## Procedure
1. Inspect the actual audio routing and phone heartbeat.
2. Create or update this note.
3. Run the smallest live test that can falsify the frequency-drift hypothesis.
4. If the result is borderline, try one hold tweak before abandoning the family.

## Expected Failure Mode
The candidate still finds a short-lived pocket but cannot hold `6 dB` for `6 s` once the source frequency drifts away from the base tone.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The run failed the `6 dB for 6 s` gate under source-frequency drift.

- Best short-lived candidate: `140 Hz / 0.095 / 244.35°`
- Best confirmation mean: `12.29 dB` reduction over the 2 confirmation repeats, but the tone-bin metric was mixed and not durable
- Final 6-second hold: `-0.539 dB` tone reduction
- Final gate failure reasons: both `reduction` and `peak`
- Candidate RMS max during the final hold: `-18.08 dBFS`
- Control RMS max during the final hold: `-17.59 dBFS`
- Candidate peak max during the final hold: `-0.50 dBFS`

## Decision
- `tune`

## Conclusion
Small source-frequency drift is enough to break the current long-hold behavior even though the search can still find a strong short-lived candidate.

## Next Step
Run the amplitude-modulation-only variant next, then the combined frequency-drift + amplitude-modulation variant, to see whether the failure is specific to frequency drift or more general source variance.

## Notes
This is a human-audible live experiment only; no simulation is allowed for this objective.
