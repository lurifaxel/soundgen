# Experiment: reduction-first SPSA 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-02-00
- End time:   2026-05-29:06-07-00

## Purpose
Check whether ranking SPSA candidates by the actual reduction metric first, instead of tone-only priority, produces a better 10-second quiet spot.

## Hypothesis
If candidate selection prefers phone RMS reduction first and tone telemetry only as a tiebreaker, then the final candidate will be more likely to survive a 10-second hold because it is chosen on the same metric used by the success gate.

## Control
The previous long-hold SPSA run that selected the candidate by tone-heavy priority and collapsed at `10 s`.

## Variable
Use the same tighter SPSA schedule, but let reduction_db drive best-candidate selection and confirmation ranking.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the final 10-second hold.

## Stop Condition
Stop if the reduction-first ranking still cannot keep the final 10-second hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, smaller SPSA step sizes, reduction-first candidate selection
- Source settings: JBL Flip 5 source, source amplitude `0.16`
- Anti-noise settings: Mac output device `2`, anti-noise amplitude within the same search bounds
- Commit hash: current working tree before this run
- Hardware check: confirm the phone heartbeat, mic meter, JBL visibility, and Mac output devices before starting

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
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The better reduction-ranked candidate still falls apart during the 10-second hold.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The reduction-first ranking did not rescue the 10-second hold.

Key results:
- Best reduction-ranked candidate during the SPSA search: `140 Hz / 0.094 / 303.45°`
- Confirmed mean reduction: `-2.51 dB` over 2 repeats
- Final 10-second hold reduction: `-3.99 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

Notable pattern:
- Ranking by reduction rather than tone priority did choose a more sensible candidate than the tone-heavy version.
- That was still not enough to keep the long hold positive.
- The controller can move toward a locally better reduction point, but the 10-second hold still drifts into worse-than-control territory.

## Decision
- `tune`

## Conclusion
Selecting candidates by actual reduction first is directionally better than tone-heavy ranking, but the current geometry still cannot hold the result for `10 s`.

## Next Step
Try a real hold-stability change or geometry change; candidate ranking alone is not enough.

## Notes
This is still the same harness and geometry; only the candidate ranking changes.
