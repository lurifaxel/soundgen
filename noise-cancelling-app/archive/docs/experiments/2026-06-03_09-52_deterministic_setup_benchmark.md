# Experiment: deterministic setup benchmark

## Status
- `done`
- Start time: 2026-06-03:09-52-00
- End time: 2026-06-03:09-52-47

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: ~1 min
- deterministic setup run: 1.7 s
- review and writeup: ~2 min

## Purpose
Measure whether the new one-command hardware prep flow can prepare the phone/Mac testbed substantially faster than the previous manual setup workflow.

## Hypothesis
If the deterministic setup script is doing the real hardware prep work, then one command will route Mac audio, set up `adb reverse`, start or reuse the phone server and Metro, launch the phone app, enable the mic meter, and confirm preflight much faster than the old multi-step LLM-driven setup.

## Control
The same Mac, Android phone, phone server, Metro port, `adb`, and output-routing targets as the current live quiet-spot setup.

## Variable
The setup method: deterministic script versus the prior manual/LLM-driven setup sequence.

## Primary Metric
End-to-end setup time for a ready-to-run phone/Mac testbed.

## Stop Condition
Stop after one successful deterministic setup run that either confirms the new command is clearly faster than the old flow or shows that the improvement is not large enough to matter.

## Setup
- Device(s): MacBook Pro speakers, JBL Flip 5, LG_H870 Android phone
- Control path: `adb reverse` and the shared phone server on `http://127.0.0.1:8765`
- Important parameters: deterministic setup script, Metro startup/reuse, app launch, mic-meter enable, and final preflight
- Source settings: no algorithm change; only the setup path is under test
- Anti-noise settings: no algorithm change; only the setup path is under test
- Commit hash: current working tree before this benchmark
- Hardware check: confirm the script can route Mac output, configure `adb reverse`, and bring the phone to the expected screen without manual intervention

## Setup Command
```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

## Run Command
```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

## Procedure
1. Run the deterministic setup command.
2. Record the wall-clock setup time and the steps the command completed.
3. Compare the result to the prior multi-step setup workflow.
4. If the setup is not substantially faster, note which step still needs manual work.

## Expected Failure Mode
The setup still depends on a hidden manual step, or the command fails before preflight even though the hardware was already in a good state.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_testbed_setup/.../phone_server.log`
- `runs/phone_testbed_setup/.../phone_metro.log`

## Results
The deterministic prep command completed successfully and left the live phone/Mac chain ready to run.

- Wall time: `1.684 s` on the already-healthy machine state
- Mac output routed to: `MacBook Pro Speakers`
- `adb reverse` configured for both `8765` and `8081`
- Phone server was reused because it was already healthy
- Metro was reused because it was already healthy
- The Android dev client was launched onto `com.anonymous.phonenoisesource/.MainActivity`
- The mic meter was enabled and the final preflight passed

## Decision
- `promote`

## Conclusion
The new deterministic prep script collapses the phone/Mac setup into one command and removes the step-by-step manual setup that previously had to be repeated during experiment flow. On the current warm state it completed in under 2 seconds while still verifying the full chain.

## Next Step
Use `./.venv/bin/python scripts/prepare_phone_testbed.py` as the default prep step before phone/Mac experiments and compare future runs against the previous manual setup timeline if we need a stricter baseline.

## Notes
This benchmark is about setup speed, not cancellation quality.
