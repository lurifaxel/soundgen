# Experiment: Predictive launcher health-gate validation

## Status
- `aborted`
- Start time: 2026-06-04 06:16 UTC
- End time:   2026-06-04 06:18 UTC

## Purpose
Validate the dedicated one-shot `140 Hz` predictive launcher and confirm that it fails fast when the health diagnostic does not clear the visibility gate.

## Hypothesis
If the wrapper injects the quiet health diagnostic and the predictive run uses the fixed quiet baseline, then the launcher should either run the predictive hold cleanly or stop before the experiment when the source path is not usable.

## Control
Same deterministic prep, same wrapper flow, same quiet `0.06` baseline, same Mac anti-output device.

## Variable
The predictive launcher uses the current visible source path on this machine rather than a JBL device that is not currently exposed by `--list-devices`.

## Primary Metric
Whether the wrapper stops at the health diagnostic when source visibility is below gate.

## Stop Condition
Stop after one bounded validation attempt.

## Setup
- Device(s): NoMachine Audio Adapter source path, MacBook Pro Speakers anti-noise, Android phone mic
- Signal type: `140 Hz`
- Control path: `scripts/run_phone_predictive_140hz.py`
- Important parameters: fixed `--source-amplitude 0.06`, quiet health diagnostic, injected authority report
- Hardware check: verify the Mac output routing and the phone heartbeat before starting

## Setup Command
`./.venv/bin/python scripts/run_phone_predictive_140hz.py --source-output-device "NoMachine Audio Adapter" --anti-output-device "MacBook Pro Speakers"`

## Run Command
Same as setup command.

## Procedure
1. Run deterministic prep.
2. Run the quiet health diagnostic.
3. Confirm whether the wrapper stops when source visibility is below gate.

## Results
The wrapper now fails fast on a low-authority health diagnostic instead of proceeding into the predictive run. On this machine, the source path did not clear the visibility gate with `NoMachine Audio Adapter`, so the launcher stopped before running the predictive tracker.

## Conclusion
The launcher logic is correct for the bounded flow: it no longer runs the predictive search when the source path is not healthy. This validation did not prove predictive tracking on the JBL setup, because the required room source is not currently visible on this machine.

## Next Step
Re-run the predictive launcher on a machine where the JBL Flip 5 source is actually visible, or connect the intended room source before trying to validate the predictive tracker itself.
