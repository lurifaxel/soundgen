# Experiment: the next session rehearsed, with the saved 100 Hz hum (simulated)

## Status
- `done`. Made-up room; no sound, nothing recorded.
- Start time: 2026-12-25:14-21 UTC
- End time: 2026-12-25:14-45 UTC (note written afterwards)

## Purpose
Find what breaks or confuses in the next live run at a low hum, with and without `--phone-spot`.

## Method
- `hum_check.py --wav` on the [saved hum](2026-12-24_22-02_unknown_hum_recording.md), on the Mac.
- `live_run.py --rehearse --listen`, and a throwaway harness around `first_run` at 100 Hz: the hum's level and
  phase over 60 s (0.5 s steps, run forwards and back) drive the rehearsal's noise; listening for about 2 minutes.
  Trouble added after 40 s: the Mac hearing 30% less over a minute, the phone bumped on the shoulder (speaker
  path to it 35% off), head 2 or 5 cm aside, a sound stall; also a hum four times fainter.

## Results
- Hum check: "Maybe". 100 Hz 3-10 dB; 147 and 200 Hz 6-15 dB in one reading; all together only 1-2 dB quieter.
- The right ear hold was refused three times at 100 Hz ("same as for the other ear"): the speakers' paths to the
  two ears differ by 10% in the made-up room, under the 20% asked for. Fixed: below 150 Hz only 3% counts.
- The made-up phone's clock did not match the app's measured one, so `--phone-spot` rehearsed badly. Fixed.
- "Sit as you like" with the phone on the shoulder, and no word on whether the phone helped. Fixed.

dB quieter at the ears (simulated, far better than a desk will give), 60-130 s of listening:

| case | Mac alone | with phone |
|---|---|---|
| saved hum | 18.5 | 19.6 |
| saved hum, Mac hears 30% less | 11.4 | 18.3 |
| faint hum | 17.8 | 18.6 |
| faint hum, Mac hears 30% less | 11.2 | 18.0 |
| steady tone, phone bumped | 26.3 | 19.1 |

With a steady tone, head 2 or 5 cm aside changed little, and a stall was mended both ways.

## Conclusion
The phone helps when the noise at the Mac drifts and costs up to 7 dB if it is bumped, which the fallback rules do
not notice. The first real run goes without it; the second, with `--reuse last --phone-spot`, compares.

## Next step
A live run.
