# Experiment: fast relock 140 Hz hold

## Status
- `done`
- Start time: 2026-05-29:07-13-00
- End time:   2026-05-29:07-23-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Test whether shortening the score window used by the hold relock makes the controller respond quickly enough to improve the 10-second `140 Hz` hold.

## Hypothesis
If the relock step uses a shorter score window while keeping the slower confirmation path intact, then the phone-measured `140 Hz` reduction will hold better across the full 10-second window, because the controller can react more quickly to drift without changing the overall search strategy.

## Control
The previous stronger relock run that used the same relock rounds but a longer score window.

## Variable
Use a shorter relock score window while keeping calibration-seeded SPSA, phase anchoring, and the stronger local relock rounds.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if the faster relock still does not improve the long hold in a meaningful way.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, stronger relock rounds, shorter relock score window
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
Shorter relock scores improve reaction speed but not enough to overcome the geometry and source drift over the full 10 seconds.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.1036 / 291.93°`
- Best single evaluation: `8.10 dB` reduction vs local source-only control
- Confirmed mean: `0.0 dB` across the strongest repeatable candidate
- Final 10-second hold: `0.083 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Shortening the relock score window improved the search-side peak and produced stronger local relock points, including an `8.10 dB` short-lived candidate and a better `1 s` relock surface. But it still did not turn into a stable 10-second quiet spot: the final hold stayed near control at `0.083 dB`. The inner loop is more responsive, but the geometry is still dominating the hold.

## Next Step
Treat the faster relock as a better search helper, not a full stability fix. The next useful step is likely a different stabilization strategy or a geometry change.

## Notes
This run keeps the same stronger relock rounds, but gives them a shorter measurement window so they can react faster.
