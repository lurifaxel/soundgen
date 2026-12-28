# Experiment: steady and gliding tones across two Macs

## Status
- `done`. 13:29 to 13:32 UTC on 2026-12-28.
- The iPhone stood near the user's usual left-ear position.

## Purpose
Compare how well always-on cancels a steady 120 Hz tone and a tone rising toward 120.2 Hz.

## Method
The other Mac plays each source. The local Mac runs always-on with saved settings and its camera off.
The phone records four-second windows before, during and after cancelling.
The driver scores the early, middle and late windows against the mean of both off readings.

## Setup
The Wi-Fi setup passed before the run using the command below.

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40 --wait-sec 5
```

The local output volume is capped at 40. The remote player command is capped at 30.
A soft 120 Hz reading sets the source volume using the existing Mac microphone level rule.
The driver requires the source to exceed the phone's room floor by 6 dB.
It stops if an on window exceeds the initial off reading by more than 3 dB.

## Run Command
```bash
./.venv/bin/python runs/two_mac_glide.py http://axels-MacBook-Pro-for-Steep.local:8766
```

## Artifacts
The driver saves raw phone windows, controller logs and JSON in `runs/two-mac-glide/`.
The summary records the command, commit and actual remote volume.
The controller also writes its own report in `runs/always-on/`.

- Setup: `runs/phone_testbed_setup/20261228-132719_phone_testbed_setup/setup_report.json`.
- Phone windows, driver output and logs: `runs/two-mac-glide/20261228-132945/`.
- Controller reports: `runs/always-on/20261228-133009-701837/report.json` and
  `runs/always-on/20261228-133118-927422/report.json`.

## Limits
The phone measures one position. This does not establish what a person hears.
The glide rises for 60 seconds and then falls. Its phase at playback start is not synchronized to the controller.
The narrow-band peak can approach the room floor when cancellation is strong.
Safari reported echo cancellation off. Its track settings did not report automatic gain control or noise suppression.

## Results
Both sources played at remote volume 30. The Mac used 40. The earlier saved runs used 70.
Both short speaker checks refused the saved setting. Always-on fell back to the full test and played at partial strength.

| Source | Early, dB quieter | Middle | Late | Off readings differ | Playback starts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steady 120 Hz | -2.5 | 5.5 | 5.7 | 5.4 dB | 21.5 s |
| 120 Hz glide | 0.2 | -1.2 | 3.0 | 0.4 dB | 33 s |

The steady tone was 3.0 to 8.4 dB quieter late, depending on the off reading used.
The early windows and the glide's middle window overlap the controller's listening and speaker checks.
The glide failed the controller's startup test. Neither run showed a recorded stall.

## Next Step
Measure a fresh phone setting at volume 40 before repeating the comparison.
