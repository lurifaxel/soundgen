# Experiment: phase-lock hold tracker 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-35-00
- End time:   2026-05-29:06-38-39

## Purpose
Check whether using the phone’s dominant-bin phase estimate to phase-lock the anti-tone can keep the 140 Hz quiet spot stable across the full 10-second window.

## Hypothesis
If the phone reports the dominant 140 Hz phase on the source-only control segment and the Mac uses that phase to re-lock the anti phase before each hold segment, then the phone-measured 140 Hz reduction will improve during the full 10-second window, because the controller can track phase drift directly instead of inferring it from magnitude alone.

## Control
The previous hold-tracker SPSA run that only reached about `1.06 dB` over the full `10 s` window.

## Variable
Use phase telemetry from the phone to lock the anti-tone phase before each hold segment, with no additional hold relock SPSA rounds.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if phase-locking the anti-tone still does not keep the long hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, same tighter SPSA schedule, phase-aware hold lock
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
The dominant-bin phase estimate is too noisy or too weak to track the phase well enough, so the long hold still fails.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-063839_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-063839_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-063839_phone_quiet_spot_search/report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.1 / 263.85°`
- Best single evaluation: `5.17 dB` reduction vs local source-only control
- Confirmed mean: `-0.04 dB` across the strongest repeatable candidate
- Final 10-second hold: `0.001 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Phase-lock telemetry improved the short-lived search result, but the dominant-bin phase estimate alone did not hold the quiet spot for the full 10 seconds. The stronger short-lived candidate did not survive confirmation, so phase-locking alone is not yet a stability fix.

## Next Step
Use the phase telemetry as a helper signal, but treat long-hold stability as a separate problem from candidate selection.

## Notes
This run intentionally removes the extra micro-SPSA relock so the effect of phase locking is isolated.
