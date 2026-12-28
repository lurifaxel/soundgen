# Current Goal: Hold cancellation as a hum drifts

## Objective

Keep the quick start from a matching phone setting and sustain the reduction as a low tone changes pitch.

## Metric

Measure tone reduction in four-second iPhone windows against bracketing off recordings at a fixed listening position.
Record controller startup time, pitch and any extra tones.

## Boundary

Use the 120 Hz steady control and the 0.2 Hz per minute glide.
Keep the source level, device positions and calibration volume consistent within a comparison.

## Success criteria

Start cancelling within 10 seconds and retain at least 6 dB reduction in each of the 12, 27 and 42 second windows.
Require the two off readings to agree within 1 dB.

## Abort criteria

Stop live playback when a scored window rises more than 3 dB above the initial off reading.
Stop before playback if the phone stream or testbed setup fails.

## Validation path

Reproduce the late loss in simulation, then replay any proposed change against a steady control and a timing swing.
Repeat the fixed-phone hardware comparison after the simulation passes.
Use a separate listening test to establish what the user hears.

Before the next live validation, check the iPhone's actual placement and run a fresh Wi-Fi phone calibration
at the matching volume. Run steady and glide in the same session. Do not reuse prior calibration for validation.
The 13:54 comparison and 14:04 repeat cannot establish left-ear reduction because the iPhone was later found
on the floor; movement time and displacement are unknown. Raw results remain unchanged.

The last run reached 6.2 seconds to playback on both tones and 2.8 dB reduction in the late glide window.
[Two-Mac comparison](2026-12-28_13-32_optional_recalibrated_steady_and_glide.md)
