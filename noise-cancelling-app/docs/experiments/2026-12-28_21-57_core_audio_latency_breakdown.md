# Experiment: Core Audio latency breakdown (built-in vs headphone jack)

## Status
- `done`. 2026-12-28, about 21:11 to 21:16 UTC. Written afterwards from saved tool outputs.
- Silent property inspection only; no audio played or recorded.

## Purpose
Separate the fixed Core Audio delay reported in [the native delay probe](2026-12-27_17-31_native_delay_probe.md)
into device latency, stream latency, and safety offset, and check whether the wired Sony headset exposes a jack
microphone.

## Command
```sh
sh scripts/native_delay_probe.sh --list
```

Run three times on the main Mac at 44.1 kHz (buffer 512, allowed range 14 to 4096):
1. No headphones connected.
2. Sony WH-1000XM-series headset connected over 3.5 mm jack, powered off.
3. Same headset connected over 3.5 mm jack, powered on.

## Results

| Device (44.1 kHz) | Device latency | Stream latency | Safety offset | Total fixed |
| --- | ---: | ---: | ---: | ---: |
| MacBook Pro Speakers | 65 smp (1.5 ms) | 639 smp (14.5 ms) | 74 smp (1.7 ms) | 17.6 ms |
| MacBook Pro Microphone | 0 smp (0.0 ms) | 1328 smp (30.1 ms) | 74 smp (1.7 ms) | 31.8 ms |
| External Headphones | 66 smp (1.5 ms) | 24 smp (0.5 ms) | 70 smp (1.6 ms) | 3.6 ms |

Virtual devices (`BlackHole 2ch` at 44.1 kHz, `Microsoft Teams Audio` at 48 kHz) reported 0 samples on all three
fields.

Powering the Sony headset on did not change the reported devices or values. No `External Microphone` appeared in
either headset state.

## Conclusion
- On built-in speakers, 14.5 ms of 17.6 ms (82%) lives in `kAudioStreamPropertyLatency`.
- On the built-in microphone, 30.1 ms of 31.8 ms (95%) lives in `kAudioStreamPropertyLatency`.
- Switching output to the 3.5 mm jack cuts `stream` latency from 639 to 24 samples (0.5 ms), saving 14.0 ms.
- Device latency and safety offset are small and nearly constant (~1.5 to 3.2 ms).
- Buffer tuning, hog mode, or thread priority cannot bypass Apple's built-in stream DSP delay.
- Even with a wired microphone, the MacBook speakers (17.6 ms fixed) stay too slow for open-air rushing noise.

## Decision
`keep`: do not spend more time trying to lower built-in MacBook speaker latency in software. Test Path B with
analog wired input and output on the 3.5 mm jack (same hardware clock).

## Next Step
Connect a TRRS microphone (with a 1 x TRRS male to 2 x TRS female splitter and TRRS-to-TRS adapter if needed) and
passive wired headphones or small analog desk speakers, then run:

```sh
sh scripts/native_delay_probe.sh --list
sh scripts/native_delay_probe.sh --mic "External Microphone" --speakers "External Headphones"
```
