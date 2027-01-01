# Experiment: which head tracking is best for following the ears? (drawn video)

## Status
- `done`. GitHub's macOS runner (Apple's Vision) and a cloud container (simulation). Nothing was played, no camera
  used. 2027-01-01. Written after the runs.

## Purpose
axel asked whether the app has to use Apple's head tracking, and whether it is better or worse than the scripts'.

## Method
- `see/compare_trackers.py`, run by `.github/workflows/trackers.yml`: the drawn face of `see/render.py`, 20 s facing
  the screen while moving (12 cm across, 10 cm in depth, 4 cm up), and 20 s turning 30 degrees and nodding as well.
- Face box: `Chair.swift`'s arithmetic on Vision's box. Vision points: 17 of its face points, placed on the face
  from 240 frames of known pose, then fitted as `see/pose.py` does. MediaPipe: as the scripts, distance measured once.
- Score: how far off each ear's movement since the start is.
- What it costs: `simulate_spots --spots 5 --cases 64 --camera-cm ...` (5 guided places, a random camera error of
  that size each look).

## Results
In cm, typical (median) and 9 frames in 10 within. "Seen" is the share of frames with an answer.

| Tracker | Facing: typical, 9 in 10, seen | Turning: typical, 9 in 10, seen |
| --- | --- | --- |
| Face box (the app) | 3.7, 10.1, 99% | 6.3, 21.8, 70% |
| Face box after the best straight-line correction | 4.4, 7.7, 99% | 6.0, 10.0, 70% |
| Vision points | 2.4, 4.3, 99% | 3.4, 13.1, 70% |
| MediaPipe | 0.5, 1.0, 100% | 1.8, 4.7, 100% |

Steadying over a third of a second took the wild frames out of Vision's points when facing (RMS 12 to 4.4 cm) but not
when turning (15 to 14 cm).

Following the ears, dB at both ears, head moved 4 cm / 8 cm (median of 64 made-up rooms):

| Camera wrong by | 300 Hz | 500 Hz | 700 Hz | 900 Hz |
| --- | --- | --- | --- | --- |
| 0.6 cm (MediaPipe facing) | 12.0 / 9.5 | 10.3 / 5.5 | 11.7 / 6.5 | 8.3 / 3.2 |
| 5.2 cm (about the face box) | 12.1 / 8.9 | 8.8 / 4.8 | 9.3 / 4.4 | 4.4 / 1.7 |
| one measurement, not following | 11.2 / 7.6 | 7.1 / 3.2 | 8.2 / 3.6 | 4.1 / -0.0 |

## Conclusion
- We do not have to use Apple's tracking. As the app uses it (the box only), it is clearly the worst.
- At 300 Hz the tracker hardly matters. At 700 to 900 Hz following with the box gains little over not following;
  with MediaPipe's accuracy it gains 2 to 4 dB.
- Apple's points are not clearly better than the box where it counts (turning, wild frames).
- MediaPipe has no macOS library for a Swift app (Google ships it for iOS, Android, Python and the web). Its face
  model (Apache 2.0) can be converted to run on Apple's Core ML.

## The model inside the app
MediaPipe's face landmark model, converted to Core ML (`mac/tools/convert_face_model.py`, 2.5 MB, Apache 2.0) and run
by `FaceMesh.swift`, with the head fitted by `HeadPose.swift`. On the same drawn video:

| | Facing: typical, 9 in 10, seen | Turning: typical, 9 in 10, seen |
| --- | --- | --- |
| The app, head between the ears | 1.0, 1.3, 100% | 3.0, 7.7, 100% |
| The same points, each ear, fitted as the scripts do | 1.0, 1.4, 100% | 2.3, 6.0, 100% |

Behind MediaPipe itself (0.5 and 1.8 cm typical), far ahead of the face box (3.7 and 6.3). Between this table's runs
and the others nothing was changed but the added rows.

## Limits
The drawn face has MediaPipe's own shape, is smooth and has no hair: this favours MediaPipe, and Vision loses it in
3 of 10 turning frames, which it may not do with a real face. Apple's points were placed using this same face. The
simulation's camera error is random, while much of the box's is a fixed lean. Only a real face settles it: the
[ruler check](2026-12-23_07-35_ruler_check.md) with `--save-video`.

## Decision
`promote`: the app follows the head by MediaPipe's model; the face box is kept for presence, and as the fall back
where the model will not load.
