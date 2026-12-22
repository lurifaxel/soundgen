# Experiment: Phone quiet spot 80 Hz interleaved

## Status
- `done`

## Purpose
Test whether interleaving a source-only control before each candidate gives a trustworthy phone-feedback score for slow quiet-spot tuning.

## Hypothesis
If every anti-noise candidate is compared to its own nearby source-only control, then phone mic drift will be removed and any true local cancellation will appear as positive `reduction_db`.

## Control
For each candidate, MacBook anti-noise is turned off at the same candidate frequency/phase and scored immediately before the candidate is turned on.

## Variable
MacBook speaker anti-noise candidate: frequency in `60,80,100`, amplitude in `0.03,0.06,0.09`, phase in `0,90,180,270`.

## Primary Metric
Best and final `reduction_db`, computed as local control RMS minus candidate RMS.

## Stop Condition
Stop after the 36-candidate grid and 4s final hold. If the best score is still under 3 dB, adjust the search strategy rather than claiming cancellation.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is 80 Hz sine from JBL at amplitude `0.16`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: `source_warmup_sec=6`, `settle_sec=0.8`, `score_sec=1.2`, `baseline_sec=2`, `final_hold_sec=4`, `interleave_control=true`.
- Commit hash: `11b6fc2` plus dirty interleaved-control script change.
- Hardware check: `/api/phone-heartbeat` reported `screen=phone-noise-source`, connected state, and mic telemetry before run.

## Run Command
```bash
.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 80 \
  --source-amplitude 0.16 \
  --search-frequencies-hz 60,80,100 \
  --search-amplitudes 0.03,0.06,0.09 \
  --search-phases-deg 0,90,180,270 \
  --source-warmup-sec 6 \
  --settle-sec 0.8 \
  --score-sec 1.2 \
  --baseline-sec 2 \
  --final-hold-sec 4 \
  --interleave-control
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The best candidate is under 3 dB reduction, meaning the current candidate grid and speaker geometry are not yet enough for a useful quiet spot.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-064508_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260527-064508_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260527-064508_phone_quiet_spot_search/report.json`

## Results
Interleaved controls removed most of the apparent drift:

- Global warm baseline RMS mean: `-18.95 dBFS`
- Best local candidate: `80 Hz`, amp `0.09`, phase `180`
- Best local control RMS mean: `-19.67 dBFS`
- Best candidate RMS mean: `-19.81 dBFS`
- Best local reduction: `0.15 dB`
- No candidate reached the 3 dB threshold, much less the final 10 dB target.
- `success_10db_for_10s=false`

The reported final hold reduction was `0.97 dB`, but that value was still calculated against the global baseline. Treat it as non-decisive; the script has been fixed after this run to collect a local final control.

## Decision
- `tune`

## Conclusion
The current speaker geometry and simple candidate grid do not create a measurable quiet spot at the phone. Interleaved scoring is the correct scoring structure, but we need either better geometry, more amplitude/phase resolution, longer scoring, or a different anti-noise source placement.

## Next Step
Run a geometry or amplitude-range experiment with local final control enabled. Prefer moving the phone closer to where MacBook speaker anti-noise can interact with the JBL tone before doing a much larger search.

## Notes
This is still an 80 Hz source fixture, but the optimizer searches a frequency grid rather than reading the fixture frequency.
