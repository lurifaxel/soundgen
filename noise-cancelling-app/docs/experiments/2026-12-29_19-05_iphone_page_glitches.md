# Experiment: the iPhone page's one-second glitches and level step

## Status
- `done`, from recordings; the fix is not yet run on the iPhone. Nothing played.

## Purpose
In 84 s of a steady 120 Hz tone the iPhone (iOS 16.7, Safari) page had two glitches of about a second, one reading
126.4 Hz, and one 2.8 dB step in level.

## Method
The streamed 8 kHz sound of eight 12 s readings (`iphone-recordings-20261228-1204.zip`): exact zeros, the tone's phase
in 20 ms steps, levels in four other bands. WebKit's source (`AudioSampleDataConverter.mm`). The fixed page's own
detector run over the recordings, and the page in headless Chromium with a made-up microphone.

## Results
- Both glitches: the phase turns evenly at 6.3 Hz over the tone for 1.15 s, 61 ms of extra sound, then stops. No
  zeros, no lost samples.
- WebKit converts the microphone to the page's rate and, when 100 ms have piled up, plays it at 1/0.95 of the speed
  (pitch 126.3 Hz at 120) until 40 ms are left: 60 ms in 1.2 s. That matches. It does so in silence about its buffer:
  no count of samples shows it.
- The phone's microphone says 44.1 kHz and the page ran at 48 kHz. That the rounding of this conversion fills the
  buffer is a guess.
- Level step: the tone alone fell; the room in other bands did not fall with it, so it is probably not the
  microphone's gain. Cause unknown.
- Safari's `getSettings` reports `echoCancellation: false` and says nothing of noise suppression or automatic gain.
- The detector flags the two glitches (from 0.18 s after their start) and nothing else in the eight recordings.

## Changes
- The page runs at the microphone's own rate, so Safari has nothing to convert. It then streams at 7350 Hz, not 8000.
- A stretch is damaged if it holds exact silence, the phone mutes the microphone, or a tone runs 5% off for four
  blocks of 50 ms. No tone reading is sent for it, the stream skips a number so that whoever records starts over, and
  the heartbeat has `damaged_count`, `damaged_why`, `damaged_at_ms`.

## Limits
Whether the rate change stops the glitches needs the iPhone. A reading sent in the first 0.2 s of a glitch may hold its
start. Uploaded recordings are not flagged: compare `damaged_count` before and after. Without a tone to listen for, or
under a faint one, catching up is not seen.

## Decision
`tune`

## Next Step
Reload the page on the iPhone and read `damaged_count` after a few minutes of a steady tone: it should stay 0.
