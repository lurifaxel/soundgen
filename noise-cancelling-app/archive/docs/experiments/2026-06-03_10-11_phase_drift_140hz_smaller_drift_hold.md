# Experiment: phase drift 140 Hz smaller drift hold

## Status
- `failed`
- Start time: 2026-06-03:10-11-00
- End time: 2026-06-03:10-15-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: ~1 min
- deterministic setup run: ~2 min
- review and writeup: pending

## Purpose
Check whether a smaller controlled phase drift is still enough to let the live `140 Hz` quiet-spot path hold `6 dB` for `6 s` on the current JBL / Mac / Android setup.

## Hypothesis
If the phase drift is smaller and slower, then the current calibration-seeded SPSA hold path may be able to stay above the `6 dB` gate, because the controller will have less phase movement to absorb during the hold.

## Control
Same hardware, same `140 Hz` source tone, same `1.0` source amplitude, same calibration-seeded SPSA path as the previous phase-drift run.

## Variable
Reduce the magnitude of the source phase drift.

## Primary Metric
Tone reduction at the phone mic during a `6 s` hold, with success defined as at least `6 dB` reduction.

## Stop Condition
Stop if the smaller phase-drift run still cannot produce a positive hold reduction, or if the hardware chain becomes unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone with smaller phase drift
- Control path: `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: smaller source phase drift, calibration-seeded SPSA, interleaved source-only control, 6-second hold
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
  --source-phase-drift-deg 10 \
  --source-phase-drift-rate-hz 0.05 \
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
5. Run the smaller phase-drift test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Even a small phase drift is enough to break the quiet spot, which would mean the hold logic is still too brittle for this geometry.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Deterministic prep passed again.
- The source remained audible enough for the phone with `source_amplitude=1.0`.
- With smaller phase drift (`10 deg` at `0.05 Hz`), the controller still did not meet the `6 dB for 6 s` gate.
- The final 6-second hold ended at:
  - `reduction_db`: `-0.011 dB`
  - `tone_reduction_db`: `-0.011 dB`
- Some relock probes showed local positive tone changes, but they did not survive the full hold.

## Decision
- `tune`

## Conclusion
Smaller phase drift helped the controller find more local structure, but it still did not produce a stable 6-second cancellation win in this geometry.

## Next Step
Broaden the anti-tone search space or try an even gentler phase drift before concluding the phase-drift path is blocked.

## Notes
This is a narrower follow-up to the larger `30 deg` phase-drift run. It keeps the source audible but reduces the phase movement to see whether the hold logic can recover.
