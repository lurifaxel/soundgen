# Experiment: the delay from speaker to microphone, straight on Core Audio

## Status
- `done`. 2026-12-27, 15:31 UTC. Run by the user on the main Mac.

## Purpose
[Through PortAudio](2026-12-27_17-25_speaker_to_microphone_delay.md) the round trip was 68 ms without dropouts. How
much of that is PortAudio?

## Method
`sh scripts/native_delay_probe.sh`, built-in speakers and microphone, three quiet sweeps per rate and buffer size.
Result file `runs/delay_probe/native-20261227-153128.txt` on the main Mac.

## Results
Round trips in ms; the three sweeps agreed to 0.1 ms in every row.

| Buffer (samples) | 48 kHz | dropouts | 96 kHz | dropouts |
| --- | --- | --- | --- | --- |
| 16 | 52.1 | 3 | - | |
| 29 | - | | 51.8 | 1 |
| 32 | 52.8 | 0 | 51.8 | 2 |
| 64 | 54.1 | 0 | 52.5 | 0 |
| 128 | 56.8 | 0 | 53.8 | 0 |
| 256 | 62.1 | 0 | 56.5 | 0 |

- Shortest without dropouts: 52.5 ms (96 kHz, 64 samples), or 52.8 ms (48 kHz, 32).
- Core Audio reports 31.5 ms for the built-in microphone and 17.4 ms for the speakers: 49 ms of the 52 is fixed by
  the devices, whatever the buffer.

## Limits
One run of each setting, about a second or two each, so rare dropouts would not show. Built-in microphone only: a
headset was plugged in but showed as headphones without a microphone.

## Conclusion
Going native takes 16 ms off (68 to 52), and no more is to be had with the built-in microphone. 52 ms is still about
18 m of sound, so the conclusion of the first probe stands for the built-in chain. A wired microphone might avoid
much of the 31.5 ms; that is not measured.

## Next Step
Run it with a wired microphone that macOS sees as an input.
