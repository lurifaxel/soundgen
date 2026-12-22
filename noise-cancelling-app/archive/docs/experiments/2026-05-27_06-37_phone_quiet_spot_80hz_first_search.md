# Experiment: Phone quiet spot 80 Hz first search

## Status
- `done`

## Purpose
Test whether a slow phone-feedback search can find a MacBook speaker anti-tone candidate that reduces an 80 Hz JBL source at the Android phone mic.

## Hypothesis
If the MacBook speaker tests a small grid of anti-tone frequency, phase, and amplitude candidates, then at least one candidate will reduce phone mic RMS below the source-only baseline, because the phone metric should expose the local quiet-spot effect.

## Control
Same JBL Flip 5 source, same LG H870 phone position, same phone server, same adb reverse path. The optimizer scores only phone mic RMS and does not read the source fixture frequency.

## Variable
MacBook speaker anti-noise candidate: frequency in `60,80,100`, amplitude in `0.03,0.06,0.09`, phase in `0,90,180,270`.

## Primary Metric
Best `reduction_db = baseline_rms_dbfs - candidate_rms_dbfs`, and final hold reduction if a best candidate exists.

## Stop Condition
Stop after the small grid and a 4s final hold. If no candidate improves baseline, inspect scoring/settle time before increasing the grid.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is 80 Hz sine from JBL at amplitude `0.16`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: `settle_sec=0.8`, `score_sec=1.2`, `baseline_sec=2`, `final_hold_sec=4`.
- Commit hash: `b0b6ab4` plus dirty quiet-spot search script and this note.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3` and MacBook Pro Speakers as `2`; Android foreground was `com.anonymous.phonenoisesource/.MainActivity`; `/api/phone-heartbeat` reported connected mic telemetry.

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
  --settle-sec 0.8 \
  --score-sec 1.2 \
  --baseline-sec 2 \
  --final-hold-sec 4
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
No candidate reduces phone RMS, or the final hold is worse than baseline. That would mean this small candidate grid or short scoring window is insufficient.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-063811_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260527-063811_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260527-063811_phone_quiet_spot_search/report.json`

## Results
The run did not find a reducing candidate, but the result is not a valid anti-noise verdict:

- Initial source-only baseline RMS mean: `-28.5 dBFS`
- Baseline samples ranged from `-49.2` to `-19.6 dBFS`, showing the phone meter was still ramping after the JBL source started.
- All candidates scored around `-19.4 dBFS`, which is close to the warmed-up source level rather than evidence that every candidate amplified by 9 dB.
- Best candidate by the flawed metric: `100 Hz`, amp `0.09`, phase `270`, with `-9.1 dB` "reduction".
- Final hold: `-19.4 dBFS`, also `-9.1 dB` versus the polluted baseline.
- `success_10db_for_10s=false`.

## Decision
- `repeat`

## Conclusion
The runner needs a source warmup before baseline scoring. This experiment falsified the scoring procedure, not the quiet-spot concept.

## Next Step
Repeat with a source warmup before baseline. If the phone meter still drifts, switch to interleaved source-only control scoring for each candidate.

## Notes
Because JBL is Bluetooth and the phone meter can lag, candidate scores may need longer settle windows if the result is noisy.
