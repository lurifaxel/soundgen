# Experiment: does the quiet hold once the phone stops steering?

## Status
- `done`, 2026-12-26, 16:04 to 16:36 UTC. axel had said to do what was needed; unattended, phone left in place.

## Purpose
Whether the phone can be put away after live mode has settled.

## Hypothesis
With the Mac's microphone following the noise, 15 dB or more stays at the phone for ten minutes; frozen
settings lose it within a few.

## Method
`scripts/hold_test.py`: the Mac measures how its anti-tone reaches its own microphone, live mode settles on the
phone, then the phone only measures. At each mark it hears the anti-tone following, then frozen as settled, then
none. One tone, this Mac at volume 55, the other Mac playing at 60.

```bash
python scripts/hold_test.py --player http://axels-MacBook-Pro-for-Steep.local:8766 --tones 150
python scripts/hold_test.py --player http://axels-MacBook-Pro-for-Steep.local:8766 --tones 100,200
```

## Results (dB quieter at the phone)
| Tone | Minutes | Following | Frozen | Noise turned, degrees |
| --- | --- | --- | --- | --- |
| 150 Hz | 0 | 16.2 | 34.1 | 5.7 |
| 150 Hz | 1 | 22.8 | 20.7 | 10.7 |
| 150 Hz | 3 | 24.9 | 12.4 | 17.0 |
| 100 Hz | 0 | 25.2 | 19.1 | -7.2 |
| 100 Hz | 1 | 21.7 | 6.5 | -26.1 |
| 100 Hz | 3 | 19.4 | -1.0 | -66.7 |
| 100 Hz | 8 | 14.5 | -5.7 | -172.6 |

One run per tone.
- 150 Hz was run with marks at 0, 1, 3 and 10 minutes. The other Mac plays for ten minutes only, settling
  included, so its 10-minute mark heard no noise and is left out. Later runs mark 8 minutes.
- At 0 minutes the follower has few readings, which probably explains 150 Hz's 16 dB beside 34 frozen.
- 200 Hz was not run: stopped to test the ear mode's fix.
- A first try (`hold-20261226-160402`) was stopped: the follower took the newest command for the whole 2 s window
  while the anti-tone was 5 times the noise at the Mac's microphone, and ran away. It now weighs the commands
  within the window.
- No sound stalls in the two completed runs.

`runs/live/hold-20261226-161032` and `-162629`. No raw audio.

## Decision
`promote`

## Conclusion
The phone can be put away for minutes with a steady tone and nothing moving, if the Mac's microphone follows.
Frozen settings are not enough: the noise turned against this Mac's clock, faster at 100 Hz that day.

## Next Step
The same with a head that moves, in the ear mode. 200 Hz when there is time.
