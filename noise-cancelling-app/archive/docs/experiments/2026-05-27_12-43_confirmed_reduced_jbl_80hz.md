# Experiment: Confirmed reduced JBL 80 Hz

## Status
- `failed`

## Purpose
Test whether repeated candidate confirmation prevents a short-window false positive from becoming the final quiet-spot candidate.

## Hypothesis
If the search confirms the top candidates over repeated longer windows before final hold, then final reduction will track the confirmed average more closely, because one noisy `1.2s` score window will no longer dominate candidate selection.

## Control
Same phone placement, JBL placement, MacBook placement, adb reverse/server path, Mac system output volume `100`, generated JBL source amplitude `0.04`, and phone-estimated frequency centering.

## Variable
Add confirmation of the top `3` unique candidates with `2` repeats of `2.0s` each before the 10s final hold.

## Primary Metric
Final `success_gate.ok` and final `reduction_db` against local 10s source-only control.

## Stop Condition
Stop after final validation. If confirmed selection still produces less than `10 dB` for `10s`, treat the run as a search/scoring or geometry failure rather than proof.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is `80 Hz` sine from JBL.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: adaptive search, interleaved controls, top-3 confirmation, 10s final source-only control, 10s final hold.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated `--source-amplitude 0.04`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system output volume `100`; anti amplitudes `0.03,0.06,0.09`; adaptive max amplitude `0.18`.
- Commit hash: `ae9489a` plus uncommitted confirmation-stage harness change.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3` and MacBook Pro Speakers as `2`; `adb devices -l` showed `LGH8706faf5147`; `adb reverse --list` showed `tcp:8765` and `tcp:8081`; phone foreground was `com.anonymous.phonenoisesource/.MainActivity`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic meter streaming with a fresh timestamp.

## Run Command
```bash
.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 80 \
  --source-amplitude 0.04 \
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
The confirmed average is much lower than the best transient score and the final hold remains below `10 dB`, meaning the previous apparent quiet spot was scoring noise or a transient room/phone state.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-124518_phone_quiet_spot_search/config.json`

## Results
- Run was aborted as invalid.
- After the 5s JBL source warmup, source-only baseline was only `-61.69 dBFS`, and early auto-resolved candidates were centered at `40 Hz` instead of a confident 80 Hz source.
- The MacBook anti-noise speaker later became clearly visible at the phone, but the run had already started from a weak/incorrect source estimate.
- Immediately after stopping the run, the phone briefly reported a strong `80 Hz` estimate, then returned to idle around `-60.6 dBFS`, suggesting JBL/Bluetooth startup or phone estimator timing lag.

## Decision
- `repeat`

## Conclusion
The confirmation-stage algorithm was not meaningfully tested because the source warmup/preflight did not prove that the JBL 80 Hz tone was visible at the phone before the grid began. The runner should reject weak auto-frequency estimates instead of searching around room noise.

## Next Step
Repeat with a stronger auto-frequency confidence gate and longer JBL source warmup before grid scoring. If the phone cannot see the reduced JBL source reliably at `0.04`, increase generated source amplitude back toward `0.06` or change placement.

## Notes
The optimizer uses phone-estimated frequency centering; the `80 Hz` source frequency is the fixture, not the anti-noise search input.
