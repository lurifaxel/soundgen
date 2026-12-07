# MacBook-friendly first success path

## Purpose

This document fills the gap between the ideal outcome and the current quiet-spot experiments.

Ideal outcome: a Mac and Android app that uses noise cancelling to meaningfully reduce noise levels for the user while they are at their computer.

The next practical step should not be another broad controller search. It should be a deliberately easy physical setup that proves the MacBook speakers can affect the phone/head position enough to make a first reproducible quiet spot.

## Product-shaped milestone

A user sits at their computer. A stable annoying tone is playing. The Mac produces anti-noise and creates a measurable and audible reduction at the user's head position. The user can toggle cancellation on/off and hear the difference.

First acceptance target:

- At one fixed phone/head position.
- One stable narrowband source.
- At least `5 dB` reduction for `5 s`.
- At least `4 / 5` runs positive versus source-only.
- A human-listenable `off -> on -> off` or `A/B/A` demo exists for the same configuration.

## Recommended first geometry

Prefer an easy near-field proof geometry over a realistic room geometry.

Example:

```text
Phone / error mic   MacBook anti source          JBL source
0-20 cm left        center reference             20-100 cm right
```

This is not meant to prove whole-room cancellation. It is meant to answer the first physical-control question:

Can the MacBook speakers produce enough sound at the phone/head position to cancel a controlled source tone?

## Required metadata

Every run that claims to compare geometry or controller quality should write geometry metadata into its config/report.

Minimum fields:

```json
{
  "geometry_id": "nearfield_phone_left_mac_center_jbl_right_20cm",
  "phone_position": "0 cm left of MacBook left edge",
  "mac_position": "center reference",
  "jbl_position": "20 cm right of MacBook right edge",
  "phone_height": "same desk surface",
  "jbl_height": "same desk surface",
  "mac_output": "MacBook Pro Speakers",
  "source_output": "JBL Flip 5",
  "anti_channel": "left",
  "frequency_hz": 315,
  "source_amplitude": 0.02
}
```

Do not compare runs across geometry changes unless the geometry change is the variable under test.

## Physical feasibility gate

Before running a quiet-spot controller search, run a no-cancellation feasibility sweep.

Measure:

1. Ambient.
2. JBL source-only.
3. MacBook anti-only left.
4. MacBook anti-only right.
5. MacBook anti-only mono.

Suggested first sweep:

- `frequencies = 250, 315, 400 Hz`
- `anti_channels = left, right, mono`
- `anti_amplitudes = 0.003, 0.006, 0.012, 0.02, 0.03`
- `source_amplitude = low/moderate; enough to be visible but not dominant`

Accept a frequency/channel/geometry pair only if:

- source-only is clearly visible above ambient,
- MacBook anti-only is within roughly `0-10 dB` of source-only at the phone,
- anti-only is stable across repeats,
- no clipping or saturation is detected,
- the source tone is not so weak that the control is meaningless.

Reject with a reason otherwise.

## Anti-channel support

The MacBook anti-output path should support:

```bash
--anti-channel left
--anti-channel right
--anti-channel mono
```

Expected routing:

```python
left  = [signal, 0]
right = [0, signal]
mono  = [signal, signal]
```

Use the single channel that has the strongest and most stable authority at the phone. Do not assume mono is best.

## First quiet-spot demo path

After the physical feasibility gate admits one condition, run the simplest possible demo:

1. Fixed frequency.
2. Fixed geometry.
3. Fixed source amplitude.
4. Fixed anti-channel.
5. Brute-force or small-grid phase/amplitude search.
6. Confirm the best candidate.
7. Hold for `5 s`.
8. Run a human-listenable `off -> on -> off` segment.

The demo should produce a compact report with:

```json
{
  "geometry_id": "...",
  "frequency_hz": 315,
  "anti_channel": "left",
  "source_only_tone_dbfs": -45.2,
  "anti_only_tone_dbfs": -43.8,
  "combined_tone_dbfs": -51.0,
  "reduction_vs_source_only_db": 5.8,
  "success": true
}
```

## What this path deliberately avoids

Do not start this path with:

- broadband cancellation,
- large adaptive filters,
- replay-selected candidate families,
- Android mic-source ranking,
- head tracking,
- hardware smokes that skip the physical feasibility gate.

Those may be useful later, but this path is for the shortest credible route to a measured and audible first quiet spot.

## Next implementation tasks

1. Add `--anti-channel left|right|mono` to the MacBook anti-output paths used by the authority and quiet-spot scripts.
2. Add geometry metadata fields to run config/report artifacts.
3. Add a MacBook-friendly authority sweep script or mode.
4. Add a minimal first-success demo wrapper that runs feasibility, candidate search, final hold, and human A/B/A playback in one bounded command.
