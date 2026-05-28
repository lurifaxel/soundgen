# Current Understanding: phone GUI code-side control

## Snapshot
- Status: `active`
- Last updated: `2026-05-28 17:29 UTC`
- Scope: how much of the phone-side interaction can be driven from scripts/code instead of manual taps

## What We Know
- The phone app already exposes a control loop over HTTP: `GET /api/state`, `POST /api/command`, and `POST /api/phone-heartbeat`.
- The Mac can prepare the phone path with `adb reverse` and launch the Android dev client with the exact deep link from code.
- The app can stay on the correct screen and report `connected` without manual button presses once the deep link and server are correct.
- The phone UI has a stable launch path now when the mic stream is not auto-started.

## What Seems Non-Viable
- Relying on repeated graphical taps as the primary automation path is brittle on this device.
- Treating the phone UI as the only control surface is unnecessary for the current benchmark flow.

## What Still Looks Plausible
- Use scripts to trigger the phone tone and stop commands through the existing HTTP API.
- Use scripts to relaunch or reset the dev client through `adb` without rewriting the harness.
- Add one small control endpoint or debug action only if a specific button press cannot be mapped to an existing API call.

## Current Constraint
- Manual phone-button interaction is awkward and easy to miss; the code path is much more reliable than touch automation.

## Algorithm Overview
- The Mac runs the experiment or demo script.
- The script ensures `adb reverse`, starts or reuses the phone server, and launches the Android dev client.
- The Mac sends commands to the phone server, and the phone app executes tone playback or stops playback.

## Domain Terms
- `adb reverse`: makes the phone reach the Mac server over `127.0.0.1`.
- `dev client`: the installed Android app build used instead of Expo Go.
- `phone server`: the local HTTP process on the Mac that issues commands to the phone app.
- `heartbeat`: a status POST from the phone back to the Mac.

## Most Useful Next Experiments
- Verify whether every useful phone action already has an HTTP command or can be added as one small command.
- Confirm that the GUI can trigger the required demo flow without any manual phone taps.

## What To Change
- Prefer script-triggered phone actions over UI clicks whenever possible.
- Keep the harness intact; add only thin command hooks where needed.

## What Not To Spend Time On
- Building touch-automation around the Android UI.
- Rewriting the existing server/command harness just to avoid one or two manual taps.

## Evidence Links
- [mobile/phone-noise-source/App.js](/Users/axel/Dev/soundgen/noise-cancelling-app/mobile/phone-noise-source/App.js)
- [src/anc_gui.py](/Users/axel/Dev/soundgen/noise-cancelling-app/src/anc_gui.py)
- [docs/experiments/2026-05-28_06-35_quiet_spot_gui_hardware_demo.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_06-35_quiet_spot_gui_hardware_demo.md)

## Notes
- This snapshot is about control-path strategy only; no code changes were made for it yet.
