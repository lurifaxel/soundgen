# Experiment: Phone source authority max volume

## Status
- `done`

## Purpose
Check whether the MacBook speaker can produce enough acoustic level at the Android phone mic to plausibly cancel the JBL Flip 5 source in the current geometry.

## Hypothesis
If the current geometry and hardware are viable, then MacBook-only RMS at the phone mic will be within `6 dB` of JBL-only RMS for the target low frequencies, because anti-noise needs comparable local source authority to cancel by `10 dB`.

## Control
Same phone placement, same JBL placement, same MacBook placement, same adb reverse/server path. Mac system output volume is `100`.

## Variable
Playback source: ambient, JBL-only, then MacBook-only at multiple amplitudes for `80`, `140`, and `200 Hz`.

## Primary Metric
`anti_vs_source_db` per frequency, using the best MacBook-only amplitude.

## Stop Condition
Stop after the authority sweep. If MacBook-only is more than `6 dB` below JBL-only for any target frequency, treat current geometry/hardware as insufficient for the final proof target until placement/routing changes.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers output device `2`; LG H870 Android phone feedback mic.
- Signal type: sine tones at `80`, `140`, `200 Hz`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: source amplitude `0.16`; MacBook anti amplitudes `0.03,0.06,0.09,0.12,0.18`; Mac output volume `100`.
- Commit hash: `090850a`.
- Hardware check: `adb devices -l` showed `LGH8706faf5147`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, and mic meter active.

## Run Command
```bash
.venv/bin/python scripts/run_phone_source_authority.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
MacBook-only is much weaker than JBL-only at the phone mic, meaning current geometry/hardware cannot plausibly reach `10 dB` cancellation.

## Artifacts
- `runs/phone_source_authority/20260527-110820_phone_source_authority/config.json`
- `runs/phone_source_authority/20260527-110820_phone_source_authority/phone_mic_samples.jsonl`
- `runs/phone_source_authority/20260527-110820_phone_source_authority/report.json`

## Results
MacBook source authority was sufficient at `140 Hz` and `200 Hz`, but insufficient at `80 Hz`:

- `80 Hz`: JBL-only `-18.0 dBFS`; best MacBook-only `-32.5 dBFS`; MacBook vs JBL `-14.5 dB`; authority `false`.
- `140 Hz`: JBL-only `-23.9 dBFS`; best MacBook-only `-26.3 dBFS`; MacBook vs JBL `-2.4 dB`; authority `true`.
- `200 Hz`: JBL-only `-21.2 dBFS`; best MacBook-only `-16.9 dBFS`; MacBook vs JBL `+4.3 dB`; authority `true`.
- Overall: `2/3` target frequencies had enough authority; `all_have_authority=false`.

## Decision
- `discard`

## Conclusion
The current geometry/hardware cannot plausibly satisfy the full `80`, `140`, `200 Hz` proof target, because the MacBook speaker is about `14.5 dB` weaker than the JBL source at the phone mic for `80 Hz`. A `10 dB` cancellation target at `80 Hz` is not realistic with this placement and output chain.

## Next Step
Pause the goal for the current geometry/hardware. To resume, change placement or anti-noise source so MacBook-only authority at `80 Hz` is within roughly `6 dB` of JBL-only at the phone mic, then rerun this authority check before running the adaptive proof suite.

## Notes
This is a diagnostic experiment, not a cancellation attempt. The result does not say cancellation is impossible in general; it says this current geometry/hardware chain is insufficient for the required `80 Hz` proof.
