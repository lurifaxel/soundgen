# Experiment: the 100 Hz room tone again, with the volume limit at 60

Written afterwards, from the saved session `20261226-101111-672756`. axel ran it.

## Status
- `done`
- Start time: 2026-12-26:10-11-11

## Purpose
Whether [the run that was stopped](2026-12-26_10-05_wifi_one_spot_100hz_room_tone.md) failed because the
speakers were too weak at volume 40.

## Setup
The same tone and place, web page over Wi-Fi. Only the volume limit changed, from 40 to 60.

## Run Command
```bash
python scripts/first_run.py --no-camera --one-ear --max-tones 1 --max-volume 60
```

## Results
**15.8 dB quieter at the phone** (readings 13.1, 17.2 and 19.5). The tone at the Mac was as loud as in the
stopped run (0.0020 against 0.0021). The speakers sounded 17% different at another level, against 42% at 40.
The Mac's sound stalled once after the last check, which leaves the result standing.

## Decision
`promote`: let the limit depend on the pitch.

## Conclusion
A louder limit let a low tone from the room be cancelled. One run at each limit, so the stop at 40 is likely
but not certainly explained by the volume.

## Notes
Not backed up (`tools/backup_recordings.py backup`).
