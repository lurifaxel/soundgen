# Experiment: can the phone's clock be tracked well enough? (saved recordings)

## Status
- `done`. Analysis of saved recordings on the Mac; no sound played, nothing recorded.
- Start time: 2026-12-25:13-55 UTC
- End time: 2026-12-25:14-00 UTC (note written afterwards)

## Purpose
The phone on a shoulder can only help the Mac's microphone if the leftover error in the phone's clock rate is at
most about 0.002 rad/s at 100 Hz
([simulation](2026-12-25_13-38_phone_as_a_second_reference_simulated.md)).

## Method
Phone/Mac phasor of the same outside noise in speaker-off readings (independent of the source's clock),
against the phone's sample time. Today's sessions 09:42-11:15 UTC (400 and 200 Hz) and yesterday evening's
(100 and 800 Hz).

## Results
- Rate: -11.0 to -12.7 ppm across two days and four pitches (100 Hz: -0.0069 to -0.0080 rad/s).
- Phone lying still: phase wandered 1 degree over 128-145 s at 400 Hz, 3 degrees over 856 s at 200 Hz.
- Rate estimated from 30-120 s of a still phone, extrapolated 1-5 min: leftover 0.0000-0.0012 rad/s at 100 Hz.
  From sessions where the phone was moved: 0.0005-0.009, the position change being read as rate.
- A stored -12.4 ppm was within 0.0005 rad/s of every session today.
- No phase jumps inside a phone microphone session; the Mac's two stalls showed no step on the phone side.
- Timestamps: wall time against the phone's sample time spreads 80-200 ms, so it cannot align the two.

## Conclusion
Trackable: the rate is a constant of this phone and Mac. Use the stored value, not one estimated from a short
hold. No alignment by timestamp is needed, as the phone is measured at its spot within the same microphone
session. Limits: one phone, one Mac, sparse readings, still stretches of at most 14 minutes.

## Next step
Built as `first_run.py --listen --phone-spot` (off unless asked for), see `first_run/phone_spot.py`. Rehearsed
in the made-up room only (tests/test_phone_spot.py). A real run needs the listener.
