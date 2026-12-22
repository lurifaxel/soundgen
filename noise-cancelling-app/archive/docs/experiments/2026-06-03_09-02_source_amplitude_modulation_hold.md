# Experiment: source amplitude modulation hold

## Status
- `failed`
- Start time: 2026-06-03:09-02-00
- End time: 2026-06-03:09-05-23

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: ~1 min
- live hold run: ~9 min
- review and writeup: ~2 min

## Purpose
Check whether the current live `140 Hz` quiet-spot SPSA path can still hold `6 dB` for `6 s` when the JBL source amplitude wobbles slightly over time.

## Hypothesis
If the hold mechanism is robust enough, then small amplitude modulation of the JBL source around the base tone will still allow the controller to maintain at least `6 dB` of reduction for `6 s` against interleaved source-only control.

## Control
The JBL Flip 5 source, MacBook anti-noise path, Android phone mic, geometry, and hold algorithm stay the same. Only the source amplitude varies over time.

## Variable
Small source amplitude modulation only, centered on the current `140 Hz` base tone.

## Primary Metric
Tone reduction at `140 Hz` during the final 6-second hold, compared against matching source-only control windows while the source amplitude modulates.

## Stop Condition
Stop after one live run that clearly shows whether the current best hold mechanism can still reach `6 dB` for `6 s` under small source amplitude modulation, or after the evidence shows that this drift family is no longer promising.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise, Android phone mic
- Signal type: `140 Hz` base tone with small amplitude modulation
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: calibration-seeded SPSA, 6-second hold, interleaved source-only control, human-audible Mac speakers
- Source settings: JBL Flip 5 at the current 5 m geometry, `--source-amplitude 0.16`, `--source-variance-mode amp_mod`, `--source-amplitude-mod-depth 0.2`, `--source-amplitude-mod-rate-hz 0.1`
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
  --source-variance-mode amp_mod \
  --source-amplitude-mod-depth 0.2 \
  --source-amplitude-mod-rate-hz 0.1 \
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
3. Run the smallest live test that can falsify the amplitude-modulation hypothesis.
4. If the result is borderline, try one hold tweak before abandoning the family.

## Expected Failure Mode
The candidate still finds a short-lived pocket but cannot hold `6 dB` for `6 s` once the source amplitude changes over time.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The run failed the `6 dB for 6 s` gate under source amplitude modulation.

- Best short-lived candidate: `140 Hz / 0.07 / 251.85°`
- Best confirmation mean: `14.50 dB` reduction over the 2 confirmation repeats
- Final 6-second hold: `-0.638 dB` tone reduction
- Final gate failure reason: `reduction`
- Candidate RMS max during the final hold: `-32.80 dBFS`
- Control RMS max during the final hold: `-17.75 dBFS`
- Candidate peak max during the final hold: `-26.98 dBFS`

## Decision
- `tune`

## Conclusion
Amplitude modulation changes the source enough to break the current 6-second hold even though the controller can still find a strong short-lived candidate and pass confirmation.

## Next Step
Run the combined frequency-drift + amplitude-modulation variant next so we can see whether the failure modes stack or remain separable.

## Notes
This is a human-audible live experiment only; no simulation is allowed for this objective.
