# Current Understanding: 140 Hz authority-report seed

## Status
- `current`
- Start time: 2026-06-03:12-38-00
- End time:

## Active Goal
Build a short 140 Hz path-calibration diagnostic that estimates the Mac-to-phone secondary path and uses it to seed a predictive anti-tone, then verify that the seeded candidate is better than an uncalibrated guess.

## Previous Goal
The fresh-authority seed comparison completed as an experiment branch.

## Previous Goal Status
completed

## What We Now Believe
- A live authority report at the same source level as the search can produce a useful current-geometry seed.
- The report-derived seed is better than an uncalibrated start on the short tone metric, but it does not yet produce a stable hold.
- The anti path clearly has measurable authority at `140 Hz` in the current geometry.
- The remaining problem is hold stability and continuous tracking, not just initial seed quality.

## What We Have Ruled Out
- Using an older calibration artifact as the seed source for this geometry.
- Assuming that a good seed alone will survive the 2-second hold without a better tracking controller.

## Plausible Next Paths
- Wrap the authority-derived seed in a predictive tracking loop.
- Use the seed as the initialization for a more continuous adaptation controller.
- Keep the same hardware and source tone while testing whether the controller can follow drift rather than relocking from scratch.

## Algorithm Overview
- Measure the source and anti response at `140 Hz`.
- Estimate relative gain, phase offset, and approximate delay from the current geometry.
- Derive an initial anti-tone from that calibration.
- Use the derived seed to start a short quiet-spot search.
- Compare the seeded search against an uncalibrated start.

## Domain Terms
- `authority`: how much the Mac anti path can compete with the JBL source at the phone mic.
- `seed`: the initial anti-tone candidate derived from calibration.
- `tone metric`: the low-frequency phone measurement used to compare candidates.
- `hold`: the final period where we check whether cancellation stays stable.

## Recommendation
Treat the authority report as a good initialization step for `140 Hz`, but do not mistake it for a complete solution to stability. The next improvement should be a tracking controller, not more seed tweaking.
