# Experiment: the slider after moving the Mac

## Status
- `done`. 2026-12-27, about 15:44 to 15:45 UTC. Run by the user; read from the saved run.

## Purpose
[The slider](2026-12-27_17-41_slider_follows_the_hand.md) ended where it started at one spot. Does the start still
hold with the Mac somewhere else?

## Method
150 Hz from the other Mac at volume 60. The user was asked to move the main Mac clearly, then `quiet.py --by-ear`.
Run `runs/user/20261227-154400-060188`.

## Results
The user: "Worked quite well. But did I crash the app by pressing D ?"

| | Seconds from the first sound | Against the Mac's own null |
| --- | --- | --- |
| start (kept from the last try) | | +4.9 dB, +39 degrees |
| timing chosen | 20 | +4.9 dB, +39 degrees (left in the middle) |
| strength chosen | 44 | +3.1 dB, +39 degrees |

- Timing was searched from 16 to 84% of the slider and put back in the middle. Strength went from 2 to 78% and ended
  1.8 dB lower than the start.
- No stalls or safety stops while in use.

The player on the other Mac was found ended afterwards, at a time not known. Asked whether the tone got louder when
the quiet was turned off at the end, the user said: "yes it very obviously got louder when I stopped, I tried several
times". So the tone was still playing and the result holds.

### The D key
D, which shows the camera view, ended the window. The sound process was left behind, stuck while exiting: its main
thread waited in `Pa_Terminate` for a CoreAudio lock that did not come free. No error was saved and no crash report
was written.

## Limits
How far the Mac was moved was not noted. No microphone at the ears.

## Conclusion
Measured against the Mac's own null, the start carried over to the new spot: the timing did not change and the level
by 1.8 dB.

## Next Step
Fix the D key and the hang on exit. Repeat with a larger move, noted.
