# Experiment: how much of two recorded noises could be cancelled, by delay

## Status
- `done`. Analysis of saved 60 s recordings on the Mac; nothing played or recorded.
- Start time: 2026-12-26:10-42 UTC
- End time: 2026-12-26:10-44 UTC (note written afterwards)

## Purpose
To cancel as much as possible with this hardware: is a shorter delay worth building, or more tones?

## Method
A best-case prediction of each recording from its own past, weighed as ears weigh it, on 70-500 Hz and on the
whole sound, at the Mac's microphone. Run on the Mac by a throwaway script that is not in the repo;
`noise_cancelling/predictability.py` now does the same kind of measurement (from 90 Hz) for later recordings.

## Results
| Noise | delay | 70-500 Hz | whole sound |
|---|---|---|---|
| hum, 24 December | 250 ms | 4.6 dB | 2.6 dB |
| hum | 5 ms | 6.3 dB | 3.2 dB |
| fan | 250 ms | 0.8 dB | 0.3 dB |
| fan | 5 ms | 3.1 dB | 1.0 dB |
| fan | 2 ms | 4.4 dB | 1.2 dB |

A made-up room with five tones (100 to 400 Hz) ran with `--max-tones 5`; the anti-tones reached the cap.

## Conclusion
On these two noises, today's delay already gets most of what can be had, and a faster audio path would add
little. Cancel all the steady tones at once. Two recordings, one microphone: not a general rule. The hum check now
suggests up to five tones.

## Next step
A live run with `--max-tones 5`.
