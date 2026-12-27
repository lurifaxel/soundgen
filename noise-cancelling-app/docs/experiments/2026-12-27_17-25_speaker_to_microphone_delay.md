# Experiment: how short the Mac's speaker-to-microphone delay can be

## Status
- `done`. 2026-12-27, about 15:25 UTC. Run by the user on the main Mac; the table is from their Terminal.

## Purpose
How short can the delay from handing sound to the speakers to hearing it on the microphone be made? It decides
whether noise could be cancelled from what a microphone near its source hears, rather than by following tones.

## Method
`scripts/delay_probe.py`, built-in speakers and microphone, three quiet sweeps at each block size.

## Results
| Block (samples) | Round trip, ms (all three sweeps) | Dropouts |
| --- | --- | --- |
| 32 | 55.2 | input overflow |
| 64 | 60.4 | input overflow |
| 128 | 68.2 | none |
| 256 | 79.3 | none |
| 512 | 101.9 | none |

- Shortest without dropouts: 68 ms, at blocks of 128. 55 ms at 32 samples, with input overflow.
- The user thought the script did not exit. No process was left when looked for afterwards.

## Limits
One run. It is the built-in audio through PortAudio; a wired microphone or a different audio path was not tried.
The time sound takes through the air from speakers to microphone is included.

## Conclusion
The built-in chain takes at least 55 to 68 ms. Sound covers about 20 m in that time, so with the Mac's own speakers
a microphone near the source gives no useful head start at home. Sound that does not repeat cannot be cancelled
this way; repeating tones can still be predicted.

## Next Step
Have the script save its table.
