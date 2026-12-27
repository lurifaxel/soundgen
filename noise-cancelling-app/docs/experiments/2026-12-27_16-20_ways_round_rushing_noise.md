# Experiment: is there a way round the delay for rushing noise? (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 15:25 to 16:20 UTC. Written after the runs.
- Research summary, with sources and ranking:
  [What can be done about rushing noise](https://claude.ai/artifact/B6NkuBoC1KR5gfX2Mv3nx6).

## Purpose
The user asked whether nothing can be done about rushing noise. Tried: a learning predictor, the low part only,
and the setups reachable now that the delay is measured (68 ms through PortAudio,
[52 ms on Core Audio](2026-12-27_17-31_native_delay_probe.md)).

## Method
- `python -m noise_cancelling.simulate_airy_ideas recordings`: on the 10 airy recordings, a small network on top
  of the linear predictor (both see 64 ms), and the linear predictor on 90 Hz to 200 or 500 Hz, plain dB. The
  microphone is taken for the ear.
- `python -m noise_cancelling.simulate_airy_reach recordings --rooms 3 --distances 2 3.5 --delays 8 10 23 52 68`,
  and again with `--speakers near` for 8, 10, 23 ms.

## Results
Recordings with 3 dB(A) or more: all 48 / airy 10.

| Setup | Delay | 2 m | 3.5 m |
| --- | --- | --- | --- |
| Wired mic by the noise, speakers by the head, both on the jack | 8 ms | 31 / 4 | 39 / 8 |
| The same | 10 ms | 31 / 4 | 38 / 8 |
| Wired mic by the noise, Mac speakers | 23 ms | 16 / 0 | 26 / 0 |
| Built-in audio's delay | 52 ms | 10 / 0 | 18 / 0 |
| PortAudio's delay | 68 ms | 10 / 0 | 16 / 0 |

- Network against linear predictor, median at 1 / 3 / 10 / 42 / 114 ms: 1.3 / 0.9 / 0.3 / 0.2 / 0.1 dB against
  1.3 / 0.8 / 0.3 / 0.3 / 0.1. Only 540305 (a buzzing meter) gains.
- 90 to 200 Hz, median: 27 / 21 / 6.2 / 3.6 / 3.0 dB. 90 to 500 Hz: 11 / 4.1 / 3.2 / 2.3 / 1.8 dB.
- With the microphone at the ear and everything known (`predictability`), 52 and 68 ms give 15 of 48, none airy.

The 8 and 23 ms delays are estimates. Core Audio reports 3.6 ms for the jack's output and 17.4 ms for the
speakers; the jack's input was not measured (assumed about as fast as its output).

## Conclusion
No software gets round the delay for rush. Under about 10 ms a wired microphone by the noise helps 4 to 8 of the
airy ten, with speakers by the head. Counts near the 3 dB line move by several with the rooms drawn.

## Decision
`keep`: measure a wired microphone on the jack before building a native canceller.

## Next Step
The user finds a microphone that macOS shows as "External Microphone" and runs the native probe with it.
