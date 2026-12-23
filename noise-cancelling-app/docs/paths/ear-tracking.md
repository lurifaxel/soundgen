# Path: follow the ears by video

Status: not started. Nothing is built, and it waits for step 3 of
[cancelling at both ears](both-ears.md). With the noise measured at the ears once, the head can move
5 cm and still gain [about 12 dB or more up to 300 Hz](../experiments/2026-12-23_05-13_simulated_ear_estimates.md), so tracking matters most
for larger movements and higher tones. Figures are from
[the ear simulation](../experiments/2026-12-23_05-05_simulated_ears.md), not from hardware.

## What it is for

The quiet area is small, and a listener moves. A camera can tell where the ears are, so that the
anti-noise is aimed there.

## How exact it must be

Reduction over both ears with two signals, by how far off the assumed head position is:

| Off by | 150 Hz | 200 Hz | 300 Hz | 500 Hz |
| --- | --- | --- | --- | --- |
| 2 cm | 21 dB | 20 dB | 15 dB | 14 dB |
| 3 cm | 18 dB | 17 dB | 14 dB | 12 dB |
| 5 cm | 16 dB | 14 dB | 12 dB | 8 dB |
| 10 cm | 13 dB | 10 dB | 8 dB | 4 dB |

- **Aim for 3 cm.** Better than that gains little next to the other limits.
- **At 100 Hz and below tracking adds little.** The speakers are the limit there.

## What a position alone does not give

Moving the aim needs two things at the new place: how the speakers sound there, and how the
*noise* sounds there. A camera gives neither. Both have to come from a model or from earlier
measurements.

[Jung, Elliott and Cheer (2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5876390/) did this for a
headrest: about 20 dB up to 1 kHz with tracking, against about 10 dB up to 600 Hz without. They
measured a dummy head at 20 positions 5 cm apart beforehand, used four fixed microphones, and
picked the stored measurement nearest to the tracked position. Their loudspeakers were beside the
head, which is easier than a MacBook in front.

## Open questions

1. How far off is a webcam's estimate of ear position, above all in distance to the screen?
   [MediaPipe's face model](https://developers.googleblog.com/en/mediapipe-3d-face-transform/)
   gives positions in centimetres, but from an average face and an assumed camera. No accuracy
   figure is given there, so it must be measured. Ears are also often hidden by hair or the head.
2. How quickly must the aim follow? The canceller now needs about a second per correction.
3. How is the speakers' sound at a new ear position predicted in a room with echoes?

## Steps

| Step | Needs hardware | Done when |
| --- | --- | --- |
| 1. Ear positions from recorded or public head-pose video | no | error against the known positions is reported, per direction |
| 2. Feed that error, and head movement over time, to the simulator | no | tracked beats untracked by at least 3 dB at 300 Hz, or the path is dropped |
| 3. Live camera, showing position only | yes | position holds within 3 cm against a ruler |
| 4. Aim the anti-noise by it | yes | reduction at the ears holds while the head moves 10 cm |

Video stays on the Mac: only the ear positions are used, and no frames are saved.
