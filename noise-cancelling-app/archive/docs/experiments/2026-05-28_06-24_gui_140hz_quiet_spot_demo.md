# Experiment: GUI 140 Hz quiet spot demo

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Make the GUI able to demonstrate the best proven result so far: the JBL Flip 5 `140 Hz` quiet-spot run with MacBook anti-noise and Android phone mic feedback.

## Hypothesis
If the GUI exposes a quiet-spot demo path that runs the proven `140 Hz` search with the same hardware chain, then a human can start the demo from one place, the demo will find or reuse the winning candidate, and the logs will show a clear phone-mic dB change.

## Control
Same JBL Flip 5 source, MacBook anti-noise output, LG H870 phone feedback path, adb reverse path, and phone app state as the proven `140 Hz` run.

## Variable
Add a GUI action that launches the quiet-spot search with a `140 Hz` demo preset and presents the measured result in the log.

## Primary Metric
Whether the GUI can run the quiet-spot demo end to end and surface the final phone-mic dB reduction clearly enough for a human demo.

## Stop Condition
Stop if the GUI cannot start the demo with the expected device chain, cannot reach the phone preflight, or cannot show the final reduction in the log.

## Setup
- Device(s): JBL Flip 5 source output `3`; MacBook Pro Speakers anti-noise output `2`; LG H870 Android phone feedback mic.
- Signal type: JBL source fixture at `140 Hz`.
- Control path: phone server on `http://127.0.0.1:8765` with `adb reverse tcp:8765 tcp:8765`.
- Important parameters: `140 Hz` preset, adaptive quiet-spot search, interleaved control, confirmation repeats, and `10 s` final hold.
- Source settings: JBL output device `3`; generated source amplitude `0.16`; source frequency `140 Hz`.
- Anti-noise settings: MacBook Pro Speakers output device `2`; Mac system volume expected at a high usable level; anti-noise amplitude search up to the current configured ceiling.
- Commit hash: `ec613fa`.
- Hardware check: verify the GUI is talking to the actual Mac audio devices and the phone app is on `phone-noise-source` before starting the run.

## Run Command
Run the GUI and trigger the new quiet-spot demo action from it.

## Procedure
1. Inspect the GUI and phone state.
2. Create or update this note.
3. Add the quiet-spot demo path to the GUI.
4. Verify the GUI can launch the known-good `140 Hz` quiet-spot search.
5. Record the resulting run directory and the user-visible dB readout.

## Expected Failure Mode
The GUI can start the app and phone server but cannot actually run the quiet-spot search, or it runs it but hides the measured reduction from the user.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- `python -m py_compile src/anc_gui.py` passed.
- A short GUI smoke test using `.venv/bin/python src/noise_canceller.py --gui` launched cleanly and exited only when terminated by the wrapper, with no startup exception from the new quiet-spot demo card.
- The GUI now exposes a dedicated quiet-spot demo card with a `140 Hz` preset, JBL/MacBook device selection, and a one-button launch path for the proven search script.
- The GUI now also has a `Replay best candidate` path that reuses the latest saved quiet-spot report when one exists.

## Decision
- `promote`

## Conclusion
- The GUI can now present the proven `140 Hz` quiet-spot path from one place instead of forcing the user to assemble it manually.
- The GUI can now either rerun the search or replay the last proven candidate from disk, which makes the human demo faster and more repeatable.
- The full acoustic run still needs a real hardware demo to claim the actual reduction result from the GUI.

## Next Step
Run the new quiet-spot demo button on the actual JBL/MacBook/Android hardware and verify the logged reduction matches the proven run.

## Notes
This is a GUI integration step, not a new algorithm claim.
