# Experiment: ear positions from drawn video

## Status
- `done`
- Date: 2026-12-23. Drawn frames only: no camera, no real face.

## Purpose
See what finding the face in a picture adds to the error of the geometry.

## Hypothesis
With the face found by MediaPipe and the distance measured once, ears are within 3 cm in the
median frame.

## Control
A face of the model's own shape, painted in code, drawn as the MacBook camera would see it at
1280 x 720. It starts still and facing the screen, then turns up to 30 degrees, nods 10 degrees and
moves 12 cm across, 10 cm in depth and 4 cm up. 20 s at 15 frames a second.

## Variable
Nothing measured, or the distance from camera to eyes (taken as exact) learned on the first frames.

## Primary Metric
Distance between the reported and the true ear, both ears, all frames.

## Run Command
```bash
pip install -r requirements-camera.txt
python -m noise_cancelling.see.check_video
```

## Results
The face was found in all 300 frames. With the distance, the first 15 go to calibration. In cm.

| Measured once | Median | 9 in 10 within | Across | Depth | Up |
| --- | --- | --- | --- | --- | --- |
| nothing | 5.7 | 8.6 | 0.5 | 5.0 | 2.1 |
| distance to the eyes | 2.4 | 4.9 | 0.5 | 1.5 | 1.4 |

Movement since the start, which is what to aim by, was off by 2.3 cm in the median frame (5.0 cm in
9 of 10) with nothing measured, and 2.1 cm (4.8 cm) with the distance. The head in this run turns
while it moves, which is where most of that comes from.

## Decision
- `promote`

## Conclusion
The hypothesis holds on drawn frames. Even with the model's own face, depth is 5 cm off without
calibration: the points MediaPipe finds are not exactly where the mesh has them. The one
measurement takes out most of that.

## Next Step
The same on a real face: a ruler and the Mac's camera, sitting still at a few known places.

## Notes
This is kinder than reality. The face is smooth, evenly lit, on a plain background, without hair
or glasses, and its ears are exactly where the tracker assumes. Do not add these errors to the
[simulated spreads](2026-12-23_05-20_simulated_ear_tracking.md): that run already assumes 1.5
pixels of noise on each face point.
