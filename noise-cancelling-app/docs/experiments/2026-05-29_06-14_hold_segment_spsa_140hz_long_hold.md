# Experiment: hold-segment SPSA 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-14-00
- End time:   2026-05-29:06-31-00

## Purpose
Check whether shorter relock checkpoints during the 10-second hold can keep the 140 Hz quiet spot from drifting negative.

## Hypothesis
If the final hold is split into shorter segments with a tiny SPSA relock before each segment, then the phone-measured 140 Hz reduction will stay closer to the short-proof level during the full 10-second window, because the controller can correct drift more than once.

## Control
The previous hold-lock SPSA long-hold run that used only one mid-hold relock and still collapsed below control.

## Variable
Use shorter final-hold segments with repeated relock between segments.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if shortening the hold segments still does not keep the long hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, same tighter SPSA schedule, shorter repeated hold segments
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
  --final-hold-segment-sec 2 \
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
Shorter hold segments still fail to keep the full 10-second hold above control.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-061631_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-061631_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-061631_phone_quiet_spot_search/report.json`

## Results
The shorter 2-second hold segments did not rescue the long hold.

Key results:
- Diagnostic passed before the run: the phone saw the JBL `140 Hz` source and the Mac anti-noise path had authority.
- Best confirmed candidate during the SPSA search: `140 Hz / 0.0844 / 257.37°`
- Best confirmation mean: `1.35 dB` over 2 repeats
- Final 10-second hold reduction: `0.96 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

Notable pattern:
- Breaking the hold into five 2-second chunks with relock between chunks kept the result positive, but only around the 1 dB level.
- The added relock cadence did not turn the short-lived candidate into a durable quiet spot.
- The controller still drifts away from the stronger short-proof behavior once the full 10-second window is assembled.

## Decision
- `discard`

## Conclusion
Shorter final-hold segments alone are not enough to hold the 140 Hz quiet spot in the current geometry.

## Next Step
Stop spending time on hold segmentation variants for this geometry unless the physical setup changes or the controller gets a different stabilization strategy.

## Notes
The only intended algorithm change here is the shorter hold segment cadence.
