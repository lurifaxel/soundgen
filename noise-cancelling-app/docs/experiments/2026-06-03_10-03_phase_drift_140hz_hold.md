# Experiment: phase drift 140 Hz hold

## Status
- `failed`
- Start time: 2026-06-03:10-03-00
- End time: 2026-06-03:10-06-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: ~1 min
- deterministic setup run: ~2 min
- review and writeup: pending

## Purpose
Test whether the live `140 Hz` quiet-spot path can still hold `6 dB` for `6 s` when the source phase drifts in a controlled way.

## Hypothesis
If the source phase drifts slowly while the rest of the JBL / Mac / Android setup stays fixed, then the current calibration-seeded SPSA hold path will still achieve a measurable reduction, because the hold logic can tolerate small phase movement without losing the quiet spot immediately.

## Control
Same JBL source, MacBook anti-noise, Android phone mic, `adb reverse` path, and `140 Hz` base tone as the current live quiet-spot setup.

## Variable
Add controlled phase drift to the source tone while keeping the rest of the setup fixed.

## Primary Metric
Tone reduction at the phone mic during a `6 s` hold, with success defined as at least `6 dB` reduction.

## Stop Condition
Stop if the phase-drift run cannot keep the reduction positive for the hold window, or if the phone/Mac hardware chain becomes unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone with phase drift
- Control path: `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: controlled source phase drift, calibration-seeded SPSA, interleaved source-only control, 6-second hold
- Source settings: JBL output device `3`, source amplitude `1.0`, phase drift enabled
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti-tone amplitude/phase searched by SPSA
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat, mic meter, JBL visibility, and Mac output devices before the run

## Setup Command
```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 1.0 \
  --source-variance-mode phase_drift \
  --source-phase-drift-deg 30 \
  --source-phase-drift-rate-hz 0.1 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.03,0.06,0.09 \
  --search-phases-deg 0,90,180,270 \
  --search-mode spsa \
  --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy \
  --interleave-control \
  --final-hold-sec 6 \
  --required-success-sec 6 \
  --target-reduction-db 6
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the deterministic prep command.
5. Run the smallest meaningful phase-drift test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The current hold logic cannot tolerate slow source phase drift and the quiet spot disappears before the 6-second window completes.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Deterministic prep passed and left the phone / Mac chain ready.
- The JBL source became measurable at the phone only after increasing the source amplitude to `1.0`.
- With `30 deg` phase drift at `0.1 Hz`, the controller still did not achieve any net tone reduction in the 6-second hold.
- Final gate result:
  - `tone_reduction_db`: `0.0`
  - `reduction_db`: `0.183 dB` RMS only
  - success gate: failed on reduction

## Decision
- `tune`

## Conclusion
The current phase-drift hold strategy does not yet survive a `30 deg` drift at `140 Hz`, even when the source is loud enough for the phone to see it clearly.

## Next Step
Try a smaller phase drift or a broader anti-tone amplitude search, because the current search path is finding local structure but not a durable 6 dB hold.

## Notes
This run is intentionally narrower than the earlier source-variance experiments: it isolates source phase drift only.
