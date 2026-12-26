# Experiment: would a phone lying by the fridge give a useful head start? (simulated)

## Status
- `done`. Offline on `sounds/fridge-hum-195Hz.wav`; nothing played or recorded. 2026-12-26, about 22:00 UTC.

## Purpose
axel asked whether the phone's microphone can help as a head start on sound travelling to the listener.

## Method
Throwaway variant of `simulate_delay`: the 195 Hz tone read from a reference, guessed ahead (held or linear
prediction, the best counted) and taken from what reaches the listener. Mac microphone: 0.26 s from reading to
sound. Phone 10 cm from the fridge: 0.3 to 1.0 s (assumed: the Mac's delay plus Wi-Fi), hears the fridge 20 dB
better against the room than the Mac does, clock left 0.001 rad/s off. Room noise is pink and uncorrelated with
the fridge. Decide after one run: stop under 2 dB(A) of gain.

## Results
dB(A) quieter on the whole sound, 0.2 s window.

| Fridge against room at the Mac | Mac mic | Phone 0.3 s | 0.36 s | 0.5 s | 1.0 s |
| --- | --- | --- | --- | --- | --- |
| no room noise | 2.6 | 2.3 | 2.0 | 1.5 | 0.5 |
| 10 dB above | 1.4 | 1.3 | 1.1 | 0.9 | 0.3 |
| as loud | 0.3 | 0.3 | 0.2 | 0.2 | 0.1 |

## Limits
The phone's delay over the streamed page has not been measured. One recording, one tone, perfect speakers.

## Decision
`discard`. The phone never beats the Mac's microphone.

## Conclusion
Sound takes about 5 ms to cross 1.5 m, while the phone's reading reaches the speakers some hundreds of ms after
it was heard. The cleaner hearing does not make up for that: what limits the result is delay and the room noise
at the listener, which no reference removes.

## Next Step
None for the fridge. A wired microphone by a noise, with a few ms of delay, is the case that pays
(`2026-12-25_00-20_noise_bands_and_delay.md`).
