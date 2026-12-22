# Experiment: Half source volume health check

## Status
- `done`
- Start time: 2026-06-03 15-53-00 UTC
- End time:   2026-06-03 15-55-00 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: running

## Purpose
Check whether the current setup still gives a usable health diagnostic and source/anti visibility when the source amplitude is reduced to half of the current level.

## Hypothesis
If the source amplitude is reduced from `0.16` to `0.08`, then the phone-mic report will still show a visible source tone and a visible anti path, because the latest health checks show a large amount of headroom above ambient.

## Control
The hardware chain, `140 Hz` frequency, Mac output routing, Mac volume, phone app state, settle time, and diagnostic procedure stay the same.

## Variable
The source amplitude is reduced to `0.08` for the health diagnostic.

## Primary Metric
Whether the health diagnostic still reports `source_visible=true` and `anti_visible=true`, with usable tone confidence and no clipping.

## Stop Condition
Stop if the source becomes invisible at the phone, the anti path becomes unusable, or the diagnostic suggests that half source amplitude is too low to proceed with the current algorithm work.

## Setup
- Device(s): JBL Flip 5, MacBook Pro speakers, Android phone mic
- Signal type: `140 Hz` health diagnostic
- Control path: deterministic prep plus health diagnostic
- Important parameters: `--source-amplitude 0.08`, `--anti-amplitude 0.024`
- Source settings: JBL device volume as set by prep, generated source level `0.08`
- Anti-noise settings: Mac output device as configured by prep, Mac system volume at `100`, anti amplitude `0.024`
- Commit hash: pending
- Hardware check: confirm the Mac routes to the expected output device and the phone is on the noise-source screen with mic meter active

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --health-diagnostic --server-url http://127.0.0.1:8765 --source-output-device <id> --anti-output-device <id> --health-frequency-hz 140 --source-amplitude 0.08 --anti-amplitude 0.024`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The source tone may become too weak at the phone mic even though the anti path remains visible.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../health_diagnostic_source_waveform.wav`
- `runs/phone_source_authority/.../health_diagnostic_anti_waveform.wav`
- `runs/phone_source_authority/.../health_diagnostic_summary.svg`
- `runs/phone_source_authority/.../report.json`

## Results
Half source amplitude (`0.08`) still worked.

- Ambient start `rms_mean_dbfs`: `-42.82`
- Source `rms_mean_dbfs`: `-32.28`
- Anti `rms_mean_dbfs`: `-30.55`
- Source delta vs ambient: `+10.54 dB`
- Anti delta vs ambient: `+12.26 dB`
- Source visible: `true`
- Anti visible: `true`
- All have authority: `true`
- Source tone confidence: `14.67 dB`
- Anti tone confidence: `16.03 dB`
- No clipping detected

The wrapped command completed the health diagnostic successfully. The first wrapper attempt failed only because the wrapper looked for `report.json` in the quiet-spot run root instead of the health-diagnostic run root; the health report itself was still written correctly under `runs/phone_source_authority/...`.

## Decision
- `promote`

## Conclusion
`0.08` is a workable source amplitude for the current setup. It is much quieter than the previous diagnostic level, and the phone still sees both the source and anti paths clearly enough to proceed with algorithm work.

## Next Step
Use this calmer source level for the next predictive calibration and algorithm run.

## Notes
This is specifically a loudness sanity check, not a new algorithm branch.
