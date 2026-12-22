# Experiment: phase drift 140 Hz short segment lock

## Status
- `done`
- Start time: 2026-06-03:11-10-00
- End time: 2026-06-03:11-11-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 2 min
- deterministic setup run: 2 min
- experiment run: 15 min
- review and writeup: 3 min

## Purpose
Test whether a shorter final hold segment and more frequent relocking can preserve a `6 dB` for `6 s` quiet spot under a gentle source phase drift.

## Hypothesis
If the final hold is split into shorter segments and relocked more often, then the controller will preserve a larger reduction across the full `6 s` window, because source phase movement has less time to accumulate between corrections.

## Control
Same JBL / Mac / Android hardware chain, same `140 Hz` base tone, same `source_amplitude=1.0`, same gentle phase drift, same calibration-seeded quiet-spot path, same interleaved source-only control.

## Variable
Shorten the final hold segment length and increase relock frequency.

## Primary Metric
Tone reduction at the phone mic during a `6 s` hold, with success defined as at least `6 dB` reduction.

## Stop Condition
Stop if the shorter segments still collapse to near-zero reduction, or if the anti-tone becomes obviously too loud or unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone with phase drift
- Control path: `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: gentle source phase drift, shorter final hold segments, more frequent relocking, calibration-seeded SPSA
- Source settings: JBL output device `3`, source amplitude `1.0`, phase drift enabled
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti-tone amplitude/phase searched by the harness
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
  --source-phase-drift-deg 5 \
  --source-phase-drift-rate-hz 0.02 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.03,0.06,0.09,0.12,0.15,0.18,0.24,0.30 \
  --search-phases-deg 0,45,90,135,180,225,270,315 \
  --search-mode adaptive \
  --adaptive-rounds 2 \
  --adaptive-amplitude-step 0.06 \
  --adaptive-phase-step-deg 45 \
  --adaptive-step-decay 0.5 \
  --max-search-amplitude 0.3 \
  --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy \
  --interleave-control \
  --final-hold-sec 6 \
  --final-hold-segment-sec 0.5 \
  --final-hold-relock-rounds 4 \
  --final-hold-relock-score-sec 0.5 \
  --required-success-sec 6 \
  --target-reduction-db 6
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the deterministic prep command.
5. Run the short-segment phase-drift lock test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Shorter lock segments still fail to hold a durable positive reduction, showing that the current hold family is fundamentally too brittle under phase drift.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The short-segment phase-drift lock test still did not clear the gate.

- Best confirmed candidate: `140 Hz / 0.075 / 315.45 deg`
- Final 6-second hold tone reduction: `0.0 dB`
- Final 6-second hold RMS reduction: `0.0 dB`
- Success gate: `6 dB for 6 s`
- Outcome: failed

The shorter relock cadence did surface strong local pockets during the hold, including a `-6.0 dB` segment-level RMS reduction, but the aggregate 6-second result ended exactly at the control level.

## Decision
- `tune`

## Conclusion
The short-segment lock variant was meaningfully different from the earlier phase-drift runs, but it still did not produce a durable quiet spot. That means the current lock family is exhausted on this geometry unless a materially different stabilization strategy is introduced.

## Next Step
Try a materially different stabilization strategy or stop spending time on this exact hold family.

## Notes
This is the last obvious variant of the current hold family before calling the branch non-viable or switching to a materially different stabilization strategy.
