# Path: follow the ears by video

Status: ear positions can be read from a video (step 1), and in simulation following them pays off
(step 2). The guided run can aim by them (`--positions 5`), so far only in
the made-up room. On the Mac the camera
[follows a real face](../experiments/2026-12-24_10-41_camera_check_on_mac.md), but its accuracy is not yet
checked against a ruler and it has not aimed any anti-noise. With the noise measured at the ears once, the head can move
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

## How exact it is so far

Error of the reported ear positions. Both figures come from made-up data.

| What was tried | Nothing measured | Distance to the eyes measured once |
| --- | --- | --- |
| [People, cameras and lid angles unlike the assumed](../experiments/2026-12-23_05-20_simulated_ear_tracking.md), no images; median (9 in 10) | 6.7 cm (12) | 5.1 cm (11); 2.2 cm (4.0) with the lid angle too |
| [Drawn video of the model face itself](../experiments/2026-12-23_05-30_ear_tracking_drawn_video.md); median (9 in 10) | 5.7 cm (8.6) | 2.4 cm (4.9) |

So the 3 cm aim looks reachable in the median case, if the person measures one distance and the
lid angle is known. It is not shown on a real face.

## Follow the movement, not the place

[In simulation](../experiments/2026-12-23_05-45_following_a_moving_head.md), aim at where the
anti-noise was set up, moved by as much as the camera saw the ears move. The camera's lasting
errors then cancel, and no calibration is needed. At 300 Hz, with the head 10 cm from where it
started, that gave 21 dB (19 dB uncalibrated) against 6 dB for not following. These are upper limits.
`see/track.py` reports this movement as `moved_left` and `moved_right`. On drawn video it was off
by about 2 cm in the median frame, with or without calibration.

```bash
pip install -r requirements-camera.txt
python -m noise_cancelling.see.track 0    # live camera, positions only
```

## With only a phone measurement, one position is not enough

The figures above assume the noise and speakers are known wherever the aim is.
[When they are known only where the phone was held](../experiments/2026-12-23_06-05_reaiming_after_one_measurement.md),
camera movement alone gains nothing, also with a head model. Measuring at 5 positions 8 cm apart and
[blending them](../experiments/2026-12-23_07-20_blending_measured_positions.md) gives 11 dB against 7 dB
for one measurement at 300 Hz after a 10 cm move, with measurement errors. `solve/ear_positions.py`
does the blending. The [guided run](../first-test.md#following-your-head) measures the positions
and re-aims from the camera (`--positions 5`); so far only in the made-up room.

## Trying it on a real face

On the Mac, with a ruler, about five minutes:

```bash
pip install -r requirements-camera.txt
python -m noise_cancelling.see.ruler_check
```

It asks you to slide the Mac 10 cm each way on the desk while your head stays still, and reports
how far off the camera was. Add `--debug` to see the picture, the face points, the ears and the
numbers live in the browser.

Each run is kept in `runs/ruler/<time>/` on the Mac, out of git: the face points of every frame and
each step, written as it goes. Add `--save-video` to keep the picture too.

Nothing has to be measured first. A wrong lid angle tilts what the camera reports, and an unknown
face size stretches it, but the guided run measures the ears and follows the head with the same
camera, so both cancel. The check works both out from the slides and reports them.

Public
footage with known head positions, such as the
[UPNA database](https://www.unavarra.es/gi4e/databases/hpdb), is for non-commercial research only and
sits behind a download form, so none has been used.

## Open questions

1. How far off is it on a real face? The camera cannot see the ears reliably, so they are placed
   behind the face from typical head measures, which nobody has checked against this user. Glasses,
   hair, beards and poor light are untried. So are the MacBook camera's field of view, its place
   above the speakers.
2. How quickly must the aim follow? The canceller now needs about a second per correction.
3. How is the speakers' sound at a new ear position predicted in a room with echoes?

## Steps

| Step | Needs hardware | Done when |
| --- | --- | --- |
| 1. Ear positions from recorded or public head-pose video | no | error against the known positions is reported, per direction |
| 2. Feed that error, and head movement, to the simulator | no | done: passes from 5 cm of movement. Delay while moving is not simulated |
| 3. Live camera, showing position only | yes | position holds within 3 cm against a ruler |
| 4. Aim the anti-noise by it, from several measured positions | yes | reduction at the ears holds while the head moves 10 cm |

Video stays on the Mac: only the ear positions are used, and no frames are saved.
