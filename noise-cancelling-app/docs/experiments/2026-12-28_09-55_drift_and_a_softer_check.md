# Experiment: following a drifting hum, the correction while playing, and a softer speaker check

## Status
- `done` (simulation on the made-up Mac, and the real logs `quick-start-20261228-0917.zip`). Not yet run on a Mac.
- Start time: 2026-12-28 09:18 UTC. End time: 09:55 UTC.

## The real runs of 09:17
- The rise after 15 s (9 to 13 dB at 100 and 120 Hz) was not caused by `y`: a kept setting already plays whole. The
  level estimate, taken from 2 s and then held for 8 s of fading in, was about 10% low and caught up after the hold.
- The check swelled the hum by 2 to 3 dB at 6 to 7 s: both speakers together added as much as the hum itself.
- The check heard the speakers at 0.73 to 0.89 of the saved size, with its halves agreeing to 1 to 3%.

## Drift at the real 0.94 s delay
A 100 Hz hum, saved setting, error at the made-up ears from 14 s on (median / worst 2 s).

| hum | before this change | after | the correction left on, loud check |
| --- | --- | --- | --- |
| steady | -48 / -17 | -48 / -45 | -49 / -47 |
| pitch rising 0.05 Hz a minute | -15 / -15 | -24 / -23 | |
| pitch rising 0.2 Hz a minute | -4 / -3 | -12 / -12 | -12 / -12 |
| timing swinging 30 degrees | -15 / -2 | -16 / -10 | -10 / -5 |
| timing swinging 90 degrees | -4 / +5 | -5 / +5 | -5 / +5 |

The correction holds the hum still while it reads, so a drifting hum spoils it. The 90 degree swing moves fast enough
during the soft check to count as unsure, so it is corrected and gains nothing; with the correction off and a loud
check it read -10 / -8. With a wrong path the correction helps a lot:

With a wrong path it helps a lot:

| path wrong by | off | on |
| --- | --- | --- |
| 20% too strong | -10 | -18 |
| 30% too weak | -8 | -15 |
| 29 degrees | -7 | -12 |
| 52 degrees | -0 | -7 |

## Changes
- The pitch follows three times faster, and no half-second reading moves it more than 0.003 Hz.
- The correction works with the large buffer again (it waited for a new command every step). It runs only where the
  test or check was unsure (more than 5%) and after a stall, and moves the path at most 15% a second, but after a
  stall any distance.
- A check that was unsure counts the same. A clear check also sets how loud the speakers are heard.
- The check adds at most 15% of the hum (about 1 dB), and repeats at the old loudness if that is too soft to tell.
- At a kept setting `y` is not asked for.

## Replay
`made_up` as in the 09:30 note, 8 seeds of 3 cases: more than 4 dB quieter at the made-up ears at 6.8 to 10.8 s
(mostly 8.7), about 1 to 2 s later than with the loud check, which repeats when the soft one is too noisy.

## Next, on the Macs
Play a tone that rises from 120.0 to 120.2 Hz over a minute and read the phone every 10 s, off and on. Then the usual
start at 100 and 120 Hz, to hear the check.
