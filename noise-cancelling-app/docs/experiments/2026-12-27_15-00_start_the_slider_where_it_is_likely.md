# Experiment: could the app know where the slider's best spot is?

## Status
- `done`, saved measurements, simulation and axel's one run. 2026-12-27, about 14:50 to 15:20 UTC. Nothing was
  played. The first table is from a throwaway script, written up afterwards.

## Purpose
axel, after [their first try](2026-12-27_14-45_first_slider_try.md): it got quite good but took a while, and one
half of the slider was always better. Could the app have known which region would be best?

## Where the best setting lies
Best single knob (both speakers alike) against what cancels at the MacBook microphone, the level and timing that
sound least to both ears together.

| Where | Level | Timing |
| --- | --- | --- |
| axel's run | +5 dB | +43 degrees |
| saved ears at axel's desk, 100 and 150 Hz (35 tones) | +2.5 to +14 dB | +30 to +57, all but one |
| saved ears, 200 to 450 Hz (6 tones) | +10 to +18 dB | -135 to +120 |
| made-up rooms, 100 Hz, middle 90% | -1 to +24 dB | a 190 degree arc (median near +40) |
| made-up rooms, 150 Hz | +2 to +30 dB | a 250 degree arc (median near +60) |
| made-up rooms, 200 to 450 Hz | 30 dB wide | 280 to 300 degrees |

**Yes at this desk at 100 and 150 Hz, not in general.** One desk, one person and mostly one day.

The app had not used it: the sliders started at a timing taken against the sound system's delay, which differs
at every start. So the best spot could be anywhere on the slider.

## Changed
- The sliders start 8 dB over and 45 degrees after what cancels at the Mac, or where the last run ended.
- Two slides instead of three: timing 45 degrees either way, then level 9 dB either way. A slide left at its end
  comes again around there, and "Search wider" opens it all the way.
- The speaker test made a moment earlier is used again, not played twice.
- A new aim is played at once instead of at the next reading (about 0.6 s later).
- Logged: the level at the Mac, the knob that cancels there, every slider movement and the seconds per slide.

## Results, simulated
`python -m noise_cancelling.simulate_by_slider <runs>`, a listener who notices 3 dB, median worse-ear dB:

| | new, 2 slides | before, 3 slides | 10 yes/no answers |
| --- | --- | --- | --- |
| saved ears, 150 Hz | 17.0 | 19.4 | 12.2 |
| made-up rooms, 100 Hz | 6.8 | 8.8 | 7.1 |
| made-up rooms, 150 Hz | 3.9 | 8.9 | 6.4 |

The made-up listener never presses "Search wider", which in a room unlike axel's desk is what the button is for.
There the narrow start is clearly worse.

## Limits
The time in real use is not measured. axel's run took about 58 s to the first answer and about 50 s a slide. With
one slide fewer, a narrow start and no second speaker test, under a minute is a hope, not a result.

## Decision
`tune`: axel tries it.

## Next Step
`python scripts/quiet.py --first-time` with the 150 Hz tone, "No phone? Do it by ear". Read `slid` and `answer`
times in `report.json`.
