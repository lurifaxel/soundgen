# Experiment: Reduced JBL 80 Hz adaptive search

## Status
- `failed`

## Purpose
Test whether the borderline `80 Hz` source-authority setup can achieve measurable quiet-spot reduction when the JBL generated source amplitude is reduced further to `0.04`.

## Hypothesis
If the reduced JBL source makes MacBook authority nearly comparable at `80 Hz`, then adaptive interleaved search will find a phase/amplitude candidate with positive final reduction, because the MacBook no longer has the previous `14.5 dB` authority deficit.

## Control
Same phone placement, JBL placement, MacBook placement, adb reverse/server path, Mac system output volume `100`, and interleaved source-only scoring.

## Variable
Run adaptive quiet-spot search at `80 Hz` with generated JBL source amplitude `0.04`.

## Primary Metric
Final `success_gate.ok` and final `reduction_db` against local 10s source-only control.

## Stop Condition
Stop after the adaptive search and 10s final validation. If final reduction is near zero or negative, current setup remains insufficient despite reduced JBL amplitude. If positive but below `10 dB`, refine source amplitude or placement before running the full suite.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is `80 Hz` sine from JBL.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: adaptive search, interleaved controls, 10s final source-only control, 10s final hold.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated `--source-amplitude 0.04`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system output volume `100`; anti amplitudes `0.03,0.06,0.09`; adaptive max amplitude `0.18`.
- Commit hash: `69763cf`.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3` and MacBook Pro Speakers as `2`; `adb devices -l` showed `LGH8706faf5147`; `adb reverse --list` showed `tcp:8765` and `tcp:8081`; phone foreground was `com.anonymous.phonenoisesource/.MainActivity`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic meter streaming with a fresh timestamp; Mac output volume reported `100`.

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
The adaptive search cannot find positive final reduction, or it finds a small reduction that fails the `10 dB` for `10s` gate.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-123129_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260527-123129_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260527-123129_phone_quiet_spot_search/report.json`

## Results
- Phone-estimated source after warmup: `80 Hz`, confidence `39.5 dB`; resolved search frequencies were `60,70,80,90,100 Hz`.
- Initial source-only baseline: `-29.36 dBFS`.
- Best transient candidate: `80 Hz`, amplitude `0.09`, phase `0 deg`, with `6.70 dB` local reduction over a `1.2s` score window.
- Final 10s source-only control: `-29.34 dBFS`.
- Final 10s candidate hold: `-29.65 dBFS`.
- Final reduction: `0.31 dB`.
- Success gate: `false`; failed check was `reduction`.

## Decision
- `tune`

## Conclusion
Reducing generated JBL source amplitude to `0.04` made the optimizer find a plausible transient quiet spot, but the effect did not survive the 10-second validation hold. This is not a valid `10 dB` cancellation result.

## Next Step
Improve the search/scoring loop before running the full `80/140/200 Hz` suite. The next useful change is to require a candidate to repeat across longer or repeated local control/candidate windows before it can become the final hold candidate.

## Notes
The optimizer uses phone-estimated frequency centering; the `80 Hz` source frequency is the fixture, not the anti-noise search input.
The phone app low-frequency estimator stayed live after adding decimation in the app, so the earlier heartbeat freeze was likely caused by too much JS-side mic analysis work.
