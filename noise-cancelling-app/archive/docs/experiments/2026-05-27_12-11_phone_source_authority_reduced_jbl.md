# Experiment: Phone source authority reduced JBL

## Status
- `done`

## Purpose
Check whether reducing the generated JBL source amplitude makes the current geometry viable for the required `80`, `140`, and `200 Hz` quiet-spot target.

## Hypothesis
If JBL source amplitude is reduced from `0.16` to `0.06`, then MacBook-only level will be within `6 dB` of JBL-only level at the phone for `80 Hz`, because the previous blocker was insufficient MacBook authority relative to the JBL source.

## Control
Same phone placement, same JBL placement, same MacBook placement, same adb reverse/server path, same Mac system output volume `100`.

## Variable
Generated JBL source amplitude changes from `0.16` to `0.06`.

## Primary Metric
`anti_vs_source_db` per frequency, using the best MacBook-only amplitude.

## Stop Condition
Stop after the authority sweep. If all target frequencies have authority, proceed to adaptive proof suite. If `80 Hz` remains worse than `-6 dB`, current geometry remains insufficient.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers output device `2`; LG H870 Android phone feedback mic.
- Signal type: sine tones at `80`, `140`, `200 Hz`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: source amplitude `0.06`; MacBook anti amplitudes `0.03,0.06,0.09,0.12,0.18`.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated `--source-amplitude 0.06`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system output volume `100`; anti amplitudes `0.03,0.06,0.09,0.12,0.18`.
- Commit hash: `02764b5`.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3` and MacBook Pro Speakers as `2`; `adb devices -l` showed `LGH8706faf5147`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, and mic meter active; Mac output volume reported `100`.

## Run Command
```bash
.venv/bin/python scripts/run_phone_source_authority.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-amplitude 0.06
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
MacBook-only remains much weaker than JBL-only at `80 Hz`, meaning the current geometry/hardware still cannot plausibly reach `10 dB` cancellation for all target frequencies.

## Artifacts
- `runs/phone_source_authority/20260527-121439_phone_source_authority/config.json`
- `runs/phone_source_authority/20260527-121439_phone_source_authority/phone_mic_samples.jsonl`
- `runs/phone_source_authority/20260527-121439_phone_source_authority/report.json`

## Results
Reducing generated JBL source amplitude made the setup much closer to viable:

- `80 Hz`: JBL-only `-26.1 dBFS`; best MacBook-only `-32.6 dBFS`; MacBook vs JBL `-6.45 dB`; authority `false` by the strict `-6 dB` threshold, but borderline.
- `140 Hz`: JBL-only `-32.7 dBFS`; best MacBook-only `-26.3 dBFS`; MacBook vs JBL `+6.39 dB`; authority `true`.
- `200 Hz`: JBL-only `-29.7 dBFS`; best MacBook-only `-17.0 dBFS`; MacBook vs JBL `+12.75 dB`; authority `true`.
- Overall: `2/3` target frequencies passed authority; `80 Hz` missed by only `0.45 dB`.

## Decision
- `tune`

## Conclusion
Lowering generated JBL source amplitude from `0.16` to `0.06` materially improves current-geometry viability. The setup is still technically short at `80 Hz`, but close enough that a short adaptive proof search at reduced source amplitude is now a meaningful next experiment.

## Next Step
Run an `80 Hz` reduced-JBL adaptive quiet-spot search with `--source-amplitude 0.06`, interleaved controls, and 10s final validation. If it cannot reduce despite borderline authority, either lower JBL amplitude slightly again or change placement.

## Notes
This changes generated JBL level, not necessarily the physical Bluetooth speaker volume.
