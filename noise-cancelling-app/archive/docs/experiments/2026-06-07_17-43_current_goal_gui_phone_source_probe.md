# Current Goal: GUI phone source probe

## Previous Goal
- The previous active goal was the 180 Hz tracker software iteration goal.
- Outcome: `blocked`
- Status: the live hold path was blocked on JBL PortAudio visibility, so the tracker goal could not continue.

## Active Goal
1. Add a GUI action that picks an output device.
2. Send a short tone from that device.
3. Report the phone-side dB delta from the phone mic meter.

## Current Success Criterion
- The GUI can probe either JBL Flip 5 or MacBook Pro Speakers, and it reports the phone-side tone delta in dB from a single bounded run.
