# Experiment: repeat the comparison with a freshly measured setting

## Status
- `done`. 13:32 to 13:36 UTC on 2026-12-28.
- Both Macs and the iPhone stayed in the same setup as the first pass.

## Purpose
Check whether a fresh 120 Hz phone setting improves the steady and glide comparison.

## Method
Play 120 Hz on the other Mac at player volume 30. Run phone beside at local volume 40.
The wrapper requires a measured `RESULT: PASS` and a changed 120 Hz setting for this Mac.
It then runs the existing comparison at source volume 30, subject to its calibration limit.
The original settings file is saved and restored on exit. The wrapper also stops the remote player.

## Run Command
```bash
./.venv/bin/python runs/two_mac_recalibrate.py http://axels-MacBook-Pro-for-Steep.local:8766
```

## Artifacts
The Wi-Fi preflight passed at `runs/phone_testbed_setup/20261228-133253_phone_testbed_setup/setup_report.json`.
The wrapper saves logs, settings copies and its result in `runs/two-mac-recalibrate/`.
The comparison saves its phone windows and reports in `runs/two-mac-glide/`.
The phone-beside run writes its own report in `runs/live-ears/`.

## Limits
One phone position cannot establish what the listener hears.
The wrapper limits calibration to 110 seconds and the comparison to 220 seconds.
The comparison can stop if its source calibration rejects volume 30.

## Results
- The raw phone fit left 67% unexplained. The unattended off/on checks still passed at 6.3 and 5.0 dB.
- The 120 Hz setting changed, so the wrapper started the comparison.
- Measured speaker response size changed from 0.188 in the old setting to 0.055 at volume 40.
- The steady tone passed the short check. Cancellation started at 6 s.
- Its phone readings were 6.9, 7.3 and 7.3 dB below baseline. The two off readings differed by 0.05 dB.
- The glide passed the short check and also started at 6.2 s.
- Its phone readings were 6.8, 7.4 and 2.8 dB below baseline. The two off readings differed by 0.06 dB.
- Both runs later acquired another tone near 93 Hz. The phone measurement covers only the test tone near 120 Hz.
- Both controller reports passed and recorded no troubles. The glide still lost much of its reduction late.
- Both original settings and system volume were restored. The remote player confirmed silence.
- Calibration report: `runs/live-ears/20261228-133259-670765/report.json`.
- Wrapper logs: `runs/two-mac-recalibrate/20261228-133256/`.
- Phone windows: `runs/two-mac-glide/20261228-133415/`.
- Controller reports: `runs/always-on/20261228-133437-739924/report.json` and
  `runs/always-on/20261228-133547-859885/report.json`.

## Next Step
Replay the late glide window against controller timing and the additional 93 Hz tone.
