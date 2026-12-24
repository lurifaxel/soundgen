# Experiment: a practice version of the whole live run

## Status
- `done`
- Start time: 2026-12-24:22-50 UTC
- End time:   2026-12-24:23-05 UTC

Simulated. No sound was played and nothing ran on the Mac; recordings and sessions were copied from it.
A run of about 4 minutes of made-up time takes about 20 s; all 14 take 75 s, four at a time.

## Purpose
Find the bugs that stop a live run before the person does. Two hum runs stopped that evening although the
tests passed.

## Hypothesis
`first_run.py` unchanged, on a desk built from that evening's measurements, stops the way the real runs did
on the code of then, and shows further faults on current main.

## Control
The same desk, person and seeds for old and current code.

## Variable
The code (`b3f5333`, `8633a36`, main at `e8b7945`) and one thing going wrong per scenario.

## Primary Metric
Whether cancelling is reached, and the reduction at each ear.

## Stop Condition
Both real failures reproduced and every scenario run once on main.

## Setup
- Device(s): none. `noise_cancelling/practice/`.
- Signal type: the hum and fan recordings of that evening (their level and phase over time); a made-up
  wander where the recordings are absent.
- Control path: the real `first_run.py`: sound stream, recording, volume, phone commands and prompts. The
  sound devices, `osascript`, the clock and the phone app are stand-ins.
- Desk: speaker paths at the MacBook microphone and the ears by volume, from sessions 20261224-220521,
  -223651 and -200511 (`practice/measured.py`); 192 ms delay.
- Ears: `tonight` as measured; `quarter` (most scenarios) hears the speakers a quarter as strongly as the
  MacBook microphone, an assumption that lets a run get to cancelling.
- Commit hash: see Variable.

## Setup Command
None.

## Run Command
```bash
python scripts/practice_run.py            # every scenario; --seed 2 and 3 repeated it
python scripts/practice_run.py hum-run-22-05       # on b3f5333, with practice/ copied into it
python scripts/practice_run.py bathroom-run-22-36  # on 8633a36, the same way
```

## Procedure
Each scenario in its own process; the made-up person answers the prompts and causes the events.

## Expected Failure Mode
The desk is kinder than the real one and every scenario passes.

## Artifacts
- `runs/practice/<scenario>.{json,screen.txt,report.json,events.jsonl}`

## Results
Both real failures came out:
- `b3f5333`: a stall in the left hold, the run went on, and stopped at cancelling with "the sound stalled";
  the volume went 40 to 100.
- `8633a36`: a stall in the speaker test (redone), the right ear too faint, volume 40 to 75, then the left
  hold unsteady and "9 dB too quiet" (really "1 dB" then "12 dB"). This needed the right ear made 4 dB
  fainter and unsteadier for its first hold, and the left ears as each real hold read them.

Main, seed 1. "True" is the average over all the time cancelling, converging included.

| scenario | cancels | app dB L/R | true dB L/R |
| --- | --- | --- | --- |
| hum-run-22-05 | yes | 12/14 | 11/10 |
| bathroom-run-22-36 | no, stops at the right hold | - | - |
| baseline | yes | 12/16 | 11/11 |
| speakers-as-tonight | yes | 13/8 | 10/9 |
| stall-in-hold | yes | 30/12 | 14/12 |
| stall-while-cancelling | no, run stops | - | 10/10 |
| volume-up-in-hold | yes | 16/18 | 13/12 |
| volume-up-while-cancelling | no, run stops | - | 10/10 |
| phone-moves-in-hold | yes | 9/7 | 5/8 |
| phone-locked | yes | 17/12 | 12/11 |
| phone-stays-locked | no | - | - |
| right-ear-weaker | yes | 11/2 | 11/2 |
| quiet-speakers | yes | 5/2 | 3/2 |
| fan | no, runaway guard | - | 8/8 |

Seeds 2 and 3 gave the same yes and no in every scenario.

What would still fail in a real run:
1. "The readings are the same as for the other ear" when both are fine: 46 times in 42 runs. At 100 Hz both
   ears hear the hum almost alike, and that term outweighs the speaker paths in the comparison. The real
   session -223651 has it too: its two holds at volume 40 are judged the same ear.
2. A stall or volume change while cancelling ends the run.
3. With the phone locked the screen only says "no calibration reading from the phone".
4. Speakers weak at an ear: the run goes on and that ear gets 1 to 4 dB.
5. A phone moved during a hold can be accepted, with 5 dB at that ear.
6. The recorded fan's three tones set off the runaway guard (3 of 3 seeds); the made-up fan did not.
7. The app's figure can be far above the average while cancelling (30 against 14 dB).

Not covered: the camera and head movement, real echoes, the phone app and server, USB.

### After the ear comparison was fixed (main at `7eed7b2`, 23:10 UTC)
Fault 1 is gone: "same as for the other ear" appeared in none of the 14 scenarios. The yes and no per
scenario did not change. `bathroom-run-22-36` still stops at the right hold, which this desk makes faint and
unsteady on purpose. The fan still sets off the runaway guard.

## Decision
- `promote`

## Conclusion
The desk reproduces both stops and found one fault (1) that blocks nearly every run.

## Next Step
Fix 1 (sent to the thread that owns `first_run`), then run this again. Add each new live failure as a
scenario.

## Notes
The ear paths at 100 Hz are the weakest numbers: holds read them between a fifth and a half of what linear
speakers would give. Treat the decibels as a check of the program, not a forecast.

## Added later: the camera (2026-12-24 23:20 UTC)
`--positions 4` with a made-up camera that sees the head exactly unless the face is hidden; the desk's
angles change with the head's distance to each speaker. Scenarios `follow*`. Two ways to waste a run came
out and are fixed:
- The phone hiding the face during an ear check turned the anti-tones off, so the check read 0 dB. During
  the checks a lost face now keeps the last aim.
- A camera that never saw the face let all eight holds pass and then stayed silent. The run now asks about
  the camera right after the speaker test.

A lean of 25 cm, or looking away for 10 s, turned the anti-tones off and on again as meant. The camera's
errors are not in these scenarios.
