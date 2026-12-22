# Experiment: phase-lock strong-seed 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-41-00
- End time:   2026-05-29:06-42-09

## Purpose
Check whether starting the final hold from the strongest short-lived candidate, instead of the most repeatable but weaker confirmed candidate, improves the phase-lock hold result.

## Hypothesis
If the hold phase starts from the best instant reduction candidate and still uses the phone’s dominant-bin phase estimate to phase-lock the anti-tone before each segment, then the phone-measured 140 Hz reduction will improve over the previous phase-lock run, because the controller keeps the strongest starting point instead of collapsing to a weaker confirmation winner.

## Control
The previous phase-lock long-hold run that started from a near-zero confirmed candidate and failed to hold any meaningful reduction.

## Variable
Prefer the strongest short-lived candidate for the final hold start when it beats the confirmed mean by a clear margin.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if choosing the stronger hold seed still does not keep the long hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, same tighter SPSA schedule, phase-aware hold lock, stronger hold-seed selection
- Source settings: JBL Flip 5 source, source amplitude `0.16`
- Anti-noise settings: Mac output device `2`, anti-noise amplitude within the same search bounds
- Commit hash: current working tree before this run
- Hardware check: explicitly verify phone heartbeat, mic meter, JBL visibility, and Mac output devices before the run

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.06 \
  --search-phases-deg 0 \
  --search-mode spsa \
  --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy \
  --secondary-path-report runs/20260528-200942/secondary_path_report.json \
  --spsa-rounds 6 \
  --spsa-amplitude-step 0.01 \
  --spsa-phase-step-deg 18 \
  --spsa-move-fraction 0.4 \
  --spsa-amplitude-decay 0.8 \
  --spsa-phase-decay 0.8 \
  --spsa-seed 1 \
  --interleave-control \
  --target-reduction-db 6 \
  --required-success-sec 10 \
  --final-hold-sec 10 \
  --final-hold-segment-sec 1 \
  --final-hold-relock-rounds 0 \
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the controlled audio diagnostic first.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The stronger seed still does not hold up across the full 10-second window.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-064209_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-064209_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-064209_phone_quiet_spot_search/report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.09976 / 285.018°`
- Best single evaluation: `3.88 dB` reduction vs local source-only control
- Confirmed mean: `1.99 dB` across the strongest repeatable candidate
- Final 10-second hold: `-0.93 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Starting the hold from the strongest short-lived candidate improved the short-run search result, but it still did not survive the full 10-second hold. Seed choice helps, but it does not solve the long-hold stability problem in this geometry.

## Next Step
Use stronger-seed selection as a search aid only; the next real problem is long-hold stability or geometry, not candidate selection.

## Notes
This run keeps the phase-lock logic but changes the seed used for the hold phase.
