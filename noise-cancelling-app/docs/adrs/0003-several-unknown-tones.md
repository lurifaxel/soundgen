# 0003: Cancel several tones the controller was not told about

Status: accepted. Date: 2026-12-22. Extends [0002](0002-phasor-controller.md).

## Context

Real noise such as a fan or mains hum is several tones at frequencies nobody states in advance.
The 0002 controller handled one tone at a known frequency, failed in simulation when that
frequency was off by 0.02 Hz, and started over whenever the source changed.

## Decision

- The controller finds the tones in a raw recording from the phone (`noise_cancelling/listen/tones.py`).
- The phone reports a phasor for every requested tone from one Hann window.
- One independent controller runs per tone; the Mac plays their sum.
- Before probing, the anti-tone is tuned to the source's measured drift.
- A source change no longer restarts calibration while corrections are still making progress,
  and the speaker path is refined from the response to each correction.

- Readings are 0.4 s long and sent ten times a second on their own endpoint (`/api/tone-bank`).
  Each tone waits only after its own command changes.

## Consequences

- Tones must be at least about 8 Hz apart and within 0.1 Hz of the detected frequency.
- Only steady tones are cancelled. Hiss and sudden sounds are left as they are: locking takes
  several seconds.
- Controllers are independent, so tones that interact in a speaker (bass limiting, distortion)
  are not modelled.
