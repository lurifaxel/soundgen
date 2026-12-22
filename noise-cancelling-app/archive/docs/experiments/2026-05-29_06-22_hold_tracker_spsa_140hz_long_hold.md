# Experiment: hold-tracker SPSA 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-22-00
- End time:   2026-05-29:06-29-21

## Purpose
Check whether a more frequent adaptive hold tracker can keep the 140 Hz quiet spot stable across the full 10-second window.

## Hypothesis
If the final hold is split into 1-second segments and the controller does two small SPSA relock rounds before each next segment, then the phone-measured 140 Hz reduction will stay closer to the short-proof level during the full 10-second window, because the controller can correct drift more often.

## Control
The previous hold-segment SPSA run that used 2-second segments and only reached about `1 dB` of final reduction.

## Variable
Use 1-second hold segments and two relock rounds between segments.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if more frequent relocking still does not keep the long hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, same tighter SPSA schedule, shorter repeated hold segments, more relock rounds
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
  --final-hold-relock-rounds 2 \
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
More frequent relocking still fails to keep the full 10-second hold above control.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-0622*_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-0622*_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-0622*_phone_quiet_spot_search/report.json`

## Results
The more frequent hold tracker still did not reach the real gate.

Key results:
- Diagnostic passed before the run: the phone saw the JBL `140 Hz` source and the Mac anti-noise path had authority.
- Best confirmed candidate during the SPSA search: `140 Hz / 0.08664 / 290.202°`
- Best confirmation mean: `-2.55 dB` over 2 repeats
- Final 10-second hold reduction: `1.06 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

Notable pattern:
- Splitting the hold into 1-second segments and relocking twice between segments did improve responsiveness, but it still never got near the 6 dB target.
- The final hold stayed positive, but only around 1 dB overall.
- This is still a stability/authority problem, not just a matter of checkpoint frequency.

## Decision
- `discard`

## Conclusion
More frequent relocking during the 10-second hold is not enough to make the current geometry hold the 140 Hz quiet spot at the required reduction level.

## Next Step
Treat the hold-tracker as a useful measurement of the limit, not the solution. The next real gain likely needs a different stabilization strategy or a geometry change.

## Notes
The only intended algorithm change here is the shorter segment cadence plus more relock rounds.
