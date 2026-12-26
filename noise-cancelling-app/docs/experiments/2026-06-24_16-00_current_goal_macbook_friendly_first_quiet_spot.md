# Current Goal: MacBook-friendly first quiet spot

## Snapshot
- Status: `proposed`
- Last updated: `2026-06-24 16:00 UTC`
- Scope: restart the practical path toward the ideal outcome by proving the physical setup before another controller search.

## Goal
Build a deterministic MacBook-friendly physical feasibility gate that finds a frequency, geometry, source level, and anti-output channel where the MacBook speakers can produce useful acoustic authority at the phone/head position before running another quiet-spot controller search.

## Why now
The existing quiet-spot work has produced candidates that can look plausible offline and then fail on hardware. That means part of the loop is still optimizing algorithm candidates before the physical setup has been proven easy enough for the MacBook speakers.

The algorithm should not be asked to solve an impossible acoustic setup.

Before another controller search, prove that the MacBook can produce a clean anti-only tone at the phone that is close enough to the JBL source-only tone.

Canonical should stay as a guardrail.
The primary comparison for this goal is MacBook anti-only authority versus JBL source-only authority at the phone.

## Horizon
Three phases.

## Phase 1
Create a no-cancellation physical feasibility sweep.

Test a small frequency set first:
- `250 Hz`
- `315 Hz`
- `400 Hz`

For each frequency, measure:
- JBL source-only level at the phone.
- MacBook anti-only level with left channel only.
- MacBook anti-only level with right channel only.
- MacBook anti-only level with mono / both channels.

Use lower source amplitudes first so the JBL tone is visible but not overwhelming.

## Phase 2
Select the easiest acoustic condition.

Pick the frequency, geometry, source amplitude, and anti-channel where:
- The JBL source tone is clearly visible above ambient.
- The MacBook anti-only tone is closest to the JBL source-only level.
- There is no clipping or saturation.
- The measured level is stable across repeats.
- Left/right/mono results are recorded so the chosen channel is justified.

Reject any frequency or geometry where the MacBook anti-only level is too weak relative to the source-only level.

## Phase 3
Run one bounded quiet-spot search only on the selected condition.

Use the selected frequency, selected anti-channel, fixed source amplitude, fixed phone position, fixed JBL position, and fixed MacBook position.
Do not search across multiple frequencies or channels inside the controller search.
Only promote a controller if it is positive versus source-only in the final hold.

## Success criteria
- At least one frequency/channel/geometry pair shows sufficient MacBook authority versus JBL source-only at the phone.
- The selected pair is stable across at least three repeated measurements.
- Left/right/mono comparison identifies a preferred anti-output channel.
- The first bounded quiet-spot search on the selected pair produces positive source-only final-hold reduction.
- The result is documented with frequency, source amplitude, anti channel, geometry, and artifacts.

## Abort criteria
- Abort if no tested frequency gives enough MacBook anti-only authority.
- Abort if mono/both-channel output is less stable than a single channel and no single channel is stable.
- Abort if the selected frequency is only positive because the source tone is too weak to be a meaningful control.
- Abort if hardware geometry changes before the quiet-spot search is run.
- Abort immediately if the first bounded quiet-spot search is negative versus source-only.

## First step
Create a no-cancellation authority sweep report over frequency, geometry, and anti-channel.

It should test:
- `frequencies = 250, 315, 400 Hz`
- `anti_channels = left, right, mono`
- `source_amplitude = low enough to keep JBL visible but not dominant`
- `anti_amplitudes = 0.003, 0.006, 0.012, 0.02, 0.03`

The report should emit a ranked list of frequency/channel/geometry pairs and explicit reject reasons for weak, unstable, clipped, or source-dominated cases.

## Geometry metadata requirement
Every run in this goal must include a stable `geometry_id` and human-readable geometry fields, for example:

```json
{
  "geometry_id": "nearfield_phone_left_mac_center_jbl_right_20cm",
  "phone_position": "touching or 0 cm left of MacBook left edge",
  "mac_position": "center reference point",
  "jbl_position": "20 cm right of MacBook right edge",
  "anti_channel": "left",
  "frequency_hz": 315,
  "source_amplitude": 0.02
}
```

## Notes
This goal is intentionally physical and boring. It should prove whether the MacBook speakers have a fair chance before another algorithm search is allowed to spend hardware runs.
