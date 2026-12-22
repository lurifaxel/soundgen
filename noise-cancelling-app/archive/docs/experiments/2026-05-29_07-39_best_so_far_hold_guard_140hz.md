# Experiment: best-so-far hold guard 140 Hz

## Status
- `failed`
- Start time: 2026-05-29:07-39-00
- End time:   2026-05-29:08-00-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Check whether keeping the best `140 Hz` hold candidate seen so far prevents the long hold from drifting backward when later relock rounds are worse.

## Hypothesis
If the hold stage preserves the best tone-reduction candidate seen so far instead of letting each relock overwrite it, then the final `10 s` tone reduction will improve or at least stop collapsing back to control, because the lock loop can no longer drift downhill unnoticed.

## Control
The tone-first hold run that still let later relock rounds overwrite the current hold candidate.

## Variable
Keep a best-so-far hold candidate and only replace it when a later segment or relock round improves tone reduction.

## Primary Metric
Phone-measured `140 Hz` tone reduction in dB versus local source-only control during the full `10 s` hold.

## Stop Condition
Stop if best-so-far holding still fails to produce a meaningful gain in the final `10 s` reduction.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, LG_H870 Android phone as mic/feedback point
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, stronger relock rounds, shorter relock score window, tone-first candidate ranking, best-so-far hold guard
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
  --final-hold-relock-rounds 3 \
  --final-hold-lock-amplitude-step 0.004 \
  --final-hold-lock-phase-step-deg 4 \
  --final-hold-relock-score-sec 1.0 \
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
The hold may still track but not accumulate enough tone reduction over the full `10 s`.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The run reached the final hold but crashed while combining hold segments because the reducer did not tolerate missing tone telemetry.
- Partial behavior before the crash showed the hold candidate still drifting, so this attempt does not yet prove a better long-hold lock.

## Decision
- `retry`

## Conclusion
The best-so-far hold guard idea needs a valid reducer before it can be judged. The first attempt failed for a code-path reason, not a hardware reason.

## Next Step
Retry the same best-so-far hold idea with the reducer bug fixed, then compare the final `10 s` tone reduction to the previous tone-first run.

## Notes
This is a stabilizer tweak, not a new search strategy.
