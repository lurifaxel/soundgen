# Experiment: fine-tune always-on with sliders while it keeps cancelling

## Status
- `done`, simulated only.

## Purpose
The listener: a good experience is always on, with a bit more calibration on top that does not interrupt it.

## Changes
The by-ear sliders in always-on (`always_on/tune.py`), told to a window by `--ui` (`always_on/ui.py`): they open at what plays, move it in small steps,
have one press back, and keep the result per pitch, place and Mac.

## Method
Made-up Mac, one hum at 100 Hz. The ears are taken to need the guess turned 17 degrees and 1.2 times as strong. A
program slides to the best position of each slider.

## Results
| | change at the made-up ears |
| --- | --- |
| guess | -10 dB |
| after the timing slider | -16 dB |
| after the strength slider | -46 dB |
| back to before | -10 dB |
| next start, saved setting | -47 dB |

- The anti-tone played through all of it; no safety stop, also while sweeping the timing.
- The saved 100 Hz setting was not used on a 150 Hz hum.

## Limits
The decibels only show that the right setting is reached, not that ears can find it. No window shows them yet:
the Quiet window is being made to.

## Decision
`keep`

## Next Step
The listener tries the sliders on a real hum.
