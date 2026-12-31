# Experiment: which new spots are worth pursuing, and what hum would be clearly quieter? (simulated)

## Status
- `done`. On the main Mac, 2026-12-31, about 15:05 to 15:25 UTC. Nothing was played or recorded.

## Purpose
After the [new home spots](2026-12-31_14-25_new_home_spots_and_loop_seams.md) and the
[desk's seam fix](2026-12-31_14-35_looping_without_broken_tones.md): finish the approaches that add no noise, and
say what kind of hum would give an improvement axel clearly notices. Covering noise is not pursued: axel found it
made talk worse.

## Method
- Fixed desk on all ten spots: ear mode and continuous following. `predictability` (in the first note) and
  `simulate_airy_reach --rooms 4 --delays 10 52 150` for a microphone by the source.
- Sweep (throwaway script): a steady tone over a soft pink rush, ear mode, by pitch and by the tone's share of the
  sound as ears weigh it, head still and moved 2 cm. "Stands out" is the hum hunter's measure over 8 s.

## Results
New spots:

| Approach | 31 December spots | Dehumidifier |
| --- | --- | --- |
| Ear mode | nothing: 0.1 dB(A) at most | drone -14 dB, whole 0.9 dB unweighted, 0.2 dB(A) |
| Continuous following | 0.1 dB(A) at most | 0.3 dB(A) |
| Predicting from the Mac's microphone | at most 2 dB (one take, at 10 ms) | under 1 dB |

Microphone by the source (made-up rooms, one source, all ten spots, counting those 3 / 1 dB(A) quieter): 10 ms away
(a wire) 0 to 5 / 8 to 9 of 10 by distance; 52 ms (the Mac's own microphone path) 0 / 1 to 7; 150 ms (about a
phone over Wi-Fi, assumed) 0 / 0.

Sweep, ear mode, head still (whole sound quieter, dB(A); tone "stands out" in brackets):

| Tone's share of what ears hear | 100 Hz | 200 Hz | 300 Hz | 450 Hz |
| --- | --- | --- | --- | --- |
| 10% | 0.5 (18) | 0.4 (10) | 0.4 (9) | 0.4 (7) |
| 30% | 1.5 (23) | 1.5 (16) | 1.5 (15) | 1.5 (13) |
| 55% | 3.5 (28) | 3.4 (21) | 3.4 (19) | 3.3 (17) |
| 75% | 6.0 (32) | 6.0 (25) | 5.9 (23) | 5.9 (21) |
| 90% | 9.9 (37) | 9.8 (30) | 9.8 (28) | 9.8 (26) |

2 cm of head movement costs 0.0 to 0.8 dB, most at 450 Hz. The tone itself falls 14 to 28 dB even at 10%, where
the whole sound hardly changes.

The strongest tone in any 31 December spot stands out 7 dB (a note that comes and goes); the dehumidifier's 100 Hz
7.5 dB; the bathroom pump's 15 dB.

## Limits
Made-up desk and rush; steady tones; real hardware has done worse than this desk. The phone's levels are not sound
pressure, so how loud a hum must be in dB SPL cannot be said from these. Whether the Mac's speakers can match a
loud 100 Hz hum was not tried here. The microphone-by-source figures loop 10 s recordings.

## Ready for hardware
`sounds/buzz-pump-100Hz.wav` is a made stand-in for the pump (no recorded sample; 12 dB fade in the desk). When the
setup is back:

1. Other Mac: `git pull`, then `python3 scripts/noise_player.py --remote`.
2. This Mac: `./.venv/bin/python scripts/web_phone.py`, phone propped where the ear would be.
3. This Mac: `./.venv/bin/python scripts/live_series.py --player http://<other Mac>.local:8766
   --noises buzz-pump-100Hz.wav --hum-tones 1`.

This measures at the phone, not ear mode at two ears. `tests/test_noise_player.py` fails on main already (the glide
file has no original), with or without this file.

## Decision
- `discard`: the 31 December spots.
- The dehumidifier and pump: not worth work of their own. axel found the drone preview at best a slight touch better.

## Conclusion
A clearly noticeable gain (3 dB(A) or more) needs a steady hum that is at least about as loud to the ear as
everything else together (55%), best at 150 to 450 Hz where the speakers have more to give and ears hear it well.
The hum hunter's "clearly" or "partly" verdict is that test; no new spot comes near it.

## Next Step
Hunt for a spot where the hunter says "partly" or "clearly". Run the three steps above only if a check of the drone
fade on real hardware is still wanted.
