# Experiment: Confidence gated reduced JBL 80 Hz

## Status
- `failed`

## Purpose
Retry the confirmed-candidate 80 Hz search only after proving the phone clearly sees the JBL source during warmup.

## Hypothesis
If the runner uses a longer JBL warmup and rejects weak auto-frequency estimates, then any completed final score will be based on the actual 80 Hz source instead of room noise, because the grid will not start unless phone confidence is at least `6 dB`.

## Control
Same phone placement, JBL placement, MacBook placement, adb reverse/server path, Mac system output volume `100`, generated JBL source amplitude `0.04`, and top-candidate confirmation.

## Variable
Use the updated runner defaults: `10s` source warmup and `6 dB` minimum phone low-frequency estimate confidence for auto search.

## Primary Metric
Final `success_gate.ok` and final `reduction_db` against local 10s source-only control, if the confidence gate allows the run to proceed.

## Stop Condition
Stop if the confidence gate rejects the source estimate, or after final validation if it proceeds.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is `80 Hz` sine from JBL.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: adaptive search, interleaved controls, top-3 confirmation, 10s final source-only control, 10s final hold.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated `--source-amplitude 0.04`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system output volume `100`; anti amplitudes `0.03,0.06,0.09`; adaptive max amplitude `0.18`.
- Commit hash: `126ee9a`.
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
The confidence gate rejects the reduced JBL level, or the final hold still shows much less than `10 dB`.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-125115_phone_quiet_spot_search/config.json`

## Results
- The run stopped during source warmup before grid scoring.
- Phone low-frequency estimate after 10s warmup was `45 Hz`, magnitude `-77.3 dBFS`, confidence `5.22 dB`.
- The `6 dB` confidence gate rejected the estimate, so no candidates were scored and no final report was produced.

## Decision
- `tune`

## Conclusion
Generated JBL source amplitude `0.04` is too weak or too unreliable in the current geometry for the phone to consistently identify the intended 80 Hz source. The new confidence gate correctly prevented a misleading search around room noise.

## Next Step
Return to generated JBL source amplitude `0.06`, keep the confirmation-stage harness, and rerun the `80 Hz` adaptive search. If `0.06` still cannot produce a stable final hold, the next change should be geometry or a stronger anti-noise source rather than lowering JBL further.

## Notes
The optimizer uses phone-estimated frequency centering; the `80 Hz` source frequency is the fixture, not the anti-noise search input.
