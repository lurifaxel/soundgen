# The quiet-room test

Measures the MacBook speakers and the phone's microphone. It needs the MacBook, the phone and its USB
cable: **no separate speaker and no noise**. It needs about a minute of quiet in all, in four parts of 10 to 25 seconds. It cancels nothing, so it does not say
how much quieter a noise would get. It has been [run on the MacBook and phone](experiments/2026-12-24_09-45_quiet_room_test.md).

## Run

From `noise-cancelling-app/`, with the [one-time setup](runbook.md#once) done:

1. Get the latest code and packages:

   ```bash
   git pull
   pip install -r requirements.txt
   ```

2. Connect the phone by USB and set everything up. It must end with `"ok": true`:

   ```bash
   python scripts/prepare_phone_testbed.py
   ```

3. Allow the terminal to use the microphone. In Control Centre, set the microphone mode to Standard if
   it is offered. Then:

   ```bash
   python scripts/quiet_test.py
   ```

Each part waits for Enter, so talk and move as you like in between.

| Part | Quiet for | You do | It plays |
| --- | --- | --- | --- |
| 1. Speakers | 10 s | lay the phone on the desk in front of the keyboard, then leave everything alone | short chirps, then low tones |
| 2. Phone gain | 25 s | leave everything alone | a weak tone, with a louder one coming and going |
| 3. Left ear | 10 s | hold the phone at your left ear | eight weak tones at once |
| 4. Right ear | 10 s | hold the phone at your right ear | the same, then chirps |

A part that was disturbed says so, and only that part is done again: press Enter when it is quiet. `c` goes
on anyway and `q` stops. What was measured up to then is kept.

Add `--debug` to watch the levels of the MacBook and phone microphones and each speaker live in the
browser.

**Volume.** The setup puts the Mac at 100, and that is right here: the earlier hardware runs used 100, and
the speakers and gain controls behave differently at other levels. The tones are at most 8% of full
scale, and nothing reacts to the microphone, so they cannot run away. For a softer first listen, set up
with `--mac-output-volume 40`, then repeat at 100. Do not touch the volume during a run.

**A slow phone gain.** The short gain check shows only part of a gain that takes much longer than 10 s to
adjust. When there is time, run the longer one, with 45 s of quiet in part 2 instead of 25:

```bash
python scripts/quiet_test.py --long-gain
```

To practise without hardware, with something going wrong if you like:

```bash
python scripts/quiet_test.py --rehearse --fault "slow phone gain"
```

## What it tells you

| Line | Good | If not |
| --- | --- | --- |
| Delay | under 250 ms, and changes by at most 1 sample | the sound stalled, or the microphone and speakers run on separate clocks: close other programs and run again |
| Speakers | sound the same (within 10%) from the test tone level to the loudest anti-tone, harmonics under 3% | cancel at a lower level (`--max-anti-amplitude`) |
| Phone microphone | the weak tone stays the same when the loud one comes | the phone turns its gain up and down, which would mis-aim the anti-tones |
| Ears | few readings unexplained | the phone moved, or the room was noisy |

Both microphones hear the same speakers. A weak tone that changes at the phone only is the phone's
gain, at the Mac only the Mac's, and at both by the same amount the speakers.

"Disturbed" means that a sound came and went while the speakers played. "Not clear" about the gain means that the loud tone made too little difference at the phone, or the
readings were too noisy.

## What is saved

One folder, `runs/sessions/<UTC time>/`, with the files listed in
[first-test.md](first-test.md#what-is-saved). Keep it, also from a run that stopped. It holds all the sound at
the MacBook, so the results can be worked out again, for instance after a change in the analysis:

```bash
python -m noise_cancelling.quiet_test.results runs/sessions/<folder>
```

`report.json` also has how each speaker sounds at each ear (`ears`), which the simulator can use in place
of its made-up room. Phases there hold between the speakers at one ear, not from one ear to the other.
