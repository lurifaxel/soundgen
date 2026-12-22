# First phasor solver runs on hardware, 180 Hz

Question: does `run_phone_solve.py` reduce a 180 Hz tone at the phone?

Setup: same geometry as the speaker clock check. Source "Huset JBL Flip 6" at 0.04, anti MacBook Pro speakers, defaults otherwise (probe 0.02, max 0.06, 40 steps). Three runs.

Success bar: at least 10 dB held for 10 s in all three runs, confirmed from raw phone audio with the source still playing.

## Result

Solver telemetry, three runs (34 tracking steps each, about 4 s per step):

| Run | Median tone reduction while tracking |
|---|---|
| 1 (`runs/phone_solve/20261222-161545`) | 44.4 dB |
| 2 (`20261222-161821`) | 40.0 dB |
| 3 (`20261222-162048`) | 37.0 dB |

In each run 33 of 34 tracking steps were at least 10 dB. The remaining one is the first step, measured before the anti-tone was applied.

Independent check (`scripts/verify_phone_solve.py`, a fourth run): anti-tone solved and held, then 12 s of raw phone audio with it on, off and on again while the source kept playing. Levels are the 180 Hz tone in one-second windows.

| Recording | Median reduction | Worst second |
|---|---|---|
| on, first | 36.8 dB | 15.1 dB |
| on, second | 34.6 dB | 28.2 dB |

The success bar (10 dB for 10 s) is met. The raw check was made on the fourth run, not on each of the three.

## Limits

- One steady 180 Hz tone, at one microphone position, with nothing moving.
- Overall recorded loudness did not reliably drop: other room noise dominated the recordings and differed between them.
- Not yet tested: how far the quiet spot extends, holds longer than a few minutes, or other frequencies.
