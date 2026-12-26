# Experiment: can the camera track the phone, and is one sweep better than five holds?

## Status
- `done`, simulated only. 2026-12-26.

## Purpose
axel asked to track the phone's microphone visually too. With its position known, one slow sweep of the phone
beside the head might replace the still holds at five head positions.

## Method
`python -m noise_cancelling.simulate_phone_sweep --cases 40`: a hard-ball head in rooms with echoes, 4% reading
error, camera error on the head 0.7 cm. The five holds are off the ear by the placement error. The sweep's readings
are placed with the same error (half of it shared by all readings), fitted as a straight line in space, with the
head still. "12" and "30" are full readings (noise and both speakers) at each ear.

## Results
Median dB over both ears, position error 2 cm. "Exact" is aiming with the truth.

| Head moved | Hz | Five holds | Sweep 12 | Sweep 30 | Exact |
| --- | --- | --- | --- | --- | --- |
| 0 cm | 100 | 12.0 | 12.7 | 12.7 | 12.7 |
| 0 cm | 200 | 17.7 | 20.0 | 21.2 | 54.4 |
| 0 cm | 500 | 11.0 | 13.3 | 12.9 | 60.0 |
| 8 cm | 100 | 10.9 | 14.9 | 15.0 | 15.4 |
| 8 cm | 200 | 13.9 | 18.4 | 19.4 | 60.0 |
| 8 cm | 300 | 11.1 | 15.4 | 16.3 | 60.0 |
| 8 cm | 500 | 8.0 | 8.5 | 9.7 | 51.2 |

With 1 cm error the sweep is still 1 to 5 dB ahead at 150 to 300 Hz. At 150 Hz, head still, 6 readings an ear
gave 19.3 dB and 100 gave 23.6, against 17.4 for the holds.

Not in the model: the phone's and hand's own effect on the sound, the noise changing during the sweep, and the
phone's clock being estimated while it moves. 30 full readings an ear is about three minutes of test tones.

## Built
The phone page shows an ArUco marker; `see/phone_marker.py` places the microphone from it, the camera view draws it,
and ear mode says how far it is from the ear after each hold. In a made-up picture it is placed within 1.5 cm.
Not yet tried with a real camera and phone. The sweep itself is not built.

## Decision
`tune`

## Next Step
On the Macs: reload the phone page, run `live_cancel.py --ears`, and compare the distance shown with a ruler.
If it holds to 2 cm, build the sweep.
