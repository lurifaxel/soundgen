# Experiment: 140 Hz quiet spot proof

## Status
- `done`

## Purpose
Test whether a single-tone `140 Hz` quiet-spot run can achieve the requested `6 dB` reduction for `10 s` with the current JBL/MacBook/Android setup.

## Hypothesis
If the JBL source is strong enough to remain visible at the phone and the MacBook speaker has near-authority at `140 Hz`, then the adaptive search will find a candidate that holds at least `6 dB` for `10 s`, because the earlier authority check showed `140 Hz` was the plausible frequency in the current geometry.

## Control
Same phone placement, JBL placement, MacBook placement, adb reverse/server path, and phone app state.

## Variable
Run the quiet-spot search only at `140 Hz`, with generated JBL source amplitude starting at `0.16`.

## Primary Metric
Final `success_gate.ok` and final `reduction_db` against local `10 s` source-only control.

## Stop Condition
Stop if the source is not visible and stable at the phone, or after final validation if the candidate fails the `6 dB` for `10 s` gate.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is `140 Hz` sine from JBL.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: adaptive search, interleaved controls, top-candidate confirmation, `10 s` final source-only control, `10 s` final hold.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated `--source-amplitude 0.16` to start.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system output volume `100`; anti amplitudes `0.03,0.06,0.09`; adaptive max amplitude `0.18`.
- Commit hash: `5ebb572`.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3` and MacBook Pro Speakers as `2`; `adb devices -l` showed `LGH8706faf5147`; `adb reverse --list` showed `tcp:8765` and `tcp:8081`; phone foreground was `com.anonymous.phonenoisesource/.MainActivity`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic meter streaming with a fresh timestamp.

## Run Command
```bash
.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --search-frequencies-hz auto \
  --search-mode adaptive \
  --interleave-control \
  --confirmation-candidates 3 \
  --confirmation-repeats 2 \
  --confirmation-score-sec 2.0 \
  --final-hold-sec 10 \
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The source is not visible or the candidate fails to hold `6 dB` for `10 s`, which would mean this geometry still needs placement or source changes.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-162641_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260527-162641_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260527-162641_phone_quiet_spot_search/report.json`

## Results
- Phone-estimated source after warmup: `140 Hz`, confidence `48.9 dB`.
- Best short-window candidate: `140 Hz`, amplitude `0.105`, phase `22.5 deg`, with `13.16 dB` local reduction over a `1.2s` score window.
- Best confirmed candidate: `140 Hz`, amplitude `0.105`, phase `22.5 deg`, with repeated `2.0s` confirmation windows averaging `8.12 dB` reduction and a minimum confirmed reduction of `6.89 dB`.
- Final 10-second hold for that candidate: `7.43 dB` reduction versus the local source-only control.
- The user-requested `6 dB for 10 s` target was met.

## Decision
- `promote`

## Conclusion
The `140 Hz` quiet-spot proof succeeded on the current hardware and geometry for the user-requested threshold. This is the first JBL/MacBook/Android run that crossed the target with a 10-second hold.

## Next Step
Rerun the same `140 Hz` setup once more if you want repeatability confidence, then decide whether to generalize back toward `80 Hz` / `200 Hz` or keep the project scoped to `140 Hz`.

## Notes
The optimizer uses phone-estimated frequency centering; the `140 Hz` source frequency is the fixture, not the anti-noise search input.
