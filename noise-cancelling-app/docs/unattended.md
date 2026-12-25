# Tests that need nobody

The phone lies where one of your ears would be, and runs follow each other with no key presses. One spot
and no head, so it does not replace a run at both ears. It shows how the real speakers, the sound stalls
and the noise behave.

**It plays sound.** Start it yourself, or only after you have said that sound may be played.

## Set it up

1. MacBook where it normally stands, lid open at its usual angle, on power if you can. On battery, the
   series stops below 20%.
2. Phone on USB, propped where one ear would be, microphone towards you, unlocked. In the phone's
   developer options, turn on "Stay awake" while charging.
3. If the room has no steady hum, play a 200 Hz tone (400 Hz from small speakers) on another device 2 to
   3 m away. Without any tone, only the tests that need none run. Close other heavy programs.
4. It records the room, which may hold speech. Tell anyone who may be there.
5. In `noise-cancelling-app`: `python3 scripts/unattended_run.py`, and leave.

It gets the code and the phone ready first, and says in one sentence if something is not ready. It keeps
the Mac awake while the lid is open, at volume 40 at most, with the usual speaker cap and runaway stop. It ends by itself after
a runaway, or two tests in a row that did not finish. A test is given up after two failed runs. Ctrl+C stops it. About 30 minutes in all.

## The tests, most useful first

| Name | What runs | What it teaches |
| --- | --- | --- |
| `repeat` | the room's tone, three runs | whether it is cancelled at all, and how much runs differ |
| `last` | one run cancelling for about 10 minutes | whether the reduction lasts, and how often the sound stalls |
| `pitch` | tones from the Mac itself at 150, 200, 300, 400 and 600 Hz | how strong the speakers are by pitch |
| `stalls` | only with no tone in the room: 10 minutes on a 200 Hz tone from the Mac | how often the sound stalls |

`--only pitch` runs one of them. The results are a line per run in `runs/unattended/<time>.txt`, and each
run has its usual folder with `summary.txt`.
