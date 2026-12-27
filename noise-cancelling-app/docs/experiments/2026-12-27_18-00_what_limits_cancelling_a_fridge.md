# What limits cancelling a fridge

Simulated only, throwaway scripts, on the 30 freesound fridge and freezer recordings of
`2026-12-27_10-55_following_fridges_all_the_time.md`. Code: main after PR 338.

**Question:** even with no delay the tone follower gets about 1.6 dB. How much of a fridge as heard is in
steady tones, how much is airy, how much is lost by following badly, and does a better method close the gap?

## Split of the loudness as heard (A-weighted energy, mean of 30)

| Part | Share | dB if only this is removed |
|---|---|---|
| Removed by the continuous follower (68 ms) | 26% | 1.56 |
| Five strongest tones 90–455 Hz, removed perfectly | 32% | 1.90 |
| Every steady tone 40–1500 Hz, removed perfectly | 48% | 3.47 |
| Left over after everything tone-like: airy noise | 53% | |

"Perfectly" means the tones are cut out of the recording with hindsight. The airy part is over half the
loudness in 18 of 30. The 6 dB often quoted is one recording (501131), not a fridge in general.

The 4 the follower gets to 3 dB: tones are 82% of their loudness (median; the other 26: 35%) and the tones hold
their strength (swing 0.05 against 0.15).

## A better method: predict the waveform instead of following tones

A linear predictor (last 0.3 s, 68 ms ahead, refitted every second on the past 15 s, output kept to what
is under 500 Hz). Run causally and closed: it only hears noise minus its own sound, and adds back what it
played over the path it believes in.

| On the same 30 | mean dB | at least 1 dB | at least 3 dB | 501131 |
|---|---|---|---|---|
| Continuous follower | 1.56 | 16 | 4 | 1.4 |
| Predictor, paths 15% and 0.25 ms off | 2.52 | 23 | 7 | 6.1 |

18 recordings gain 0.5 dB or more, 1 loses that much (457069, 7.8 to 5.6: its tones are at 340–540 Hz).

How much error it stands (32 files, incl. two the split skips):

- Fine: 40% too strong; an unknown reflection 30% as strong; microphone hiss 10 dB under the noise.
- Runs away (louder, out of control): 0.5 ms timing error; 40% too strong together with 0.5 ms;
  playing up to 1000 Hz with 15% and 0.25 ms.

Not in this sim: two speakers and two ears, the Mac speaker's real response, a moving head.

## Conclusion

- Following loses little against the five tones it is allowed (26% of 32%). The tone method itself is the
  limit: it takes few tones, and only steady ones.
- Predicting the waveform is better: +1 dB on average, and 7 instead of 4 recordings at 3 dB.
- About half of a typical fridge is airy noise. The oracle split puts it at 53%; the predictor removes a
  little of it. So the app should promise to quiet hums and tonal drones, not fridges in general.

## Next step

Put the predictor in the two-speaker desk simulation with its path errors, with a runaway guard that it
needs (it can get loud when the timing is wrong). Not tried on hardware.
