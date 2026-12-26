# Experiment: the hum hunter's verdict on recorded hums

## Status
- `done`. Simulated in a cloud container; nothing was played or recorded on a Mac or phone.
- Time: 2026-12-26 about 22:44 to 22:50 UTC. Written after the runs.

## Purpose
Does the new page (`scripts/hum_hunter.py`) find hums in real recordings, give a believable verdict, and save spots
that the simulation can read?

## Hypothesis
Most household recordings get "partly" or "no"; few get "clearly"
([2026-12-25_15-10](2026-12-25_15-10_which_home_hums_would_sound_quieter.md)).

## Control and variable
The same verdict rule throughout; the recording changes. 50 recordings from freesound.org, in 8 s windows 4 s apart.

## Primary Metric
The most common verdict per recording, and the median dB(A) off the whole sound.

## Run
- Verdict: each tone that is steady over 8 s, from 90 to 450 Hz (five at most), taken down 10 dB;
  3 dB(A) or more is "clearly", 1 dB "partly".
- The page end to end: headless Chromium with `fridge.wav` (freesound 501131) as its microphone, over HTTPS.
- `python -m noise_cancelling.simulate_live_ears` on the saved spot, and on 20, 30 and 60 s of the same recording.

## Results
- 1 recording "clearly" (a Soviet fridge compressor, 3.2 dB median), 9 "partly" (fridges, freezer buzz,
  transformers, a mains hum: 1.1 to 3.0 dB), 40 "no", including every fan and vent.
- In the browser the fridge was found at 195, 146, 133, 98 and 340 Hz. The verdict moved between "partly" (53%)
  and "clearly" (59%) on this borderline sound; the saved 10 s spot said "partly", 2.6 dB.
- The saved spot loads in the simulation. It allows 4.2 dB(A) at most, but today's ear mode gets -0.1 dB(A) on it,
  and the same on 20 to 60 s of the recording: the length is not the reason.

## Decision
- `promote`: try it at home.

## Conclusion
The page finds hums and saves usable recordings. Its verdict says what cancelling the tones could be worth, not
what live mode reaches today: on this fridge live mode gets nothing, as expected for a wandering hum.

## Next Step
Walk around at home, save the best spots, and run each through the simulation.

## Notes
- Not yet tried on the Pixel. The bar's range (-100 to -20 dB of full scale) is a guess for its browser.
- The verdict flickers at its limits. The phone's microphone is uncalibrated and its low end is unknown.
