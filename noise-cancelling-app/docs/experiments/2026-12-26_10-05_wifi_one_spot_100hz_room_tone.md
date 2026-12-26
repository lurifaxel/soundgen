# Experiment: one spot, a 100 Hz tone from the room, over Wi-Fi

Written afterwards, from the saved session `20261226-100524-444316`. axel ran it.

## Status
- `failed` (nothing cancelled)
- Start time: 2026-12-26:10-05-24

## Purpose
The first tone over Wi-Fi that the Mac did not play itself.

## Setup
Mac speakers at volume 40, phone web page over Wi-Fi, phone lying still, code `96de2f0`. A 100 Hz tone that
axel started; what played it and where it stood are not recorded.

## Run Command
```bash
python scripts/first_run.py --no-camera --one-ear --max-tones 1
```

## Results
- The MacBook heard 100.00 Hz, about 11 dB louder than the Mac's own tone in
  [the run before](2026-12-26_09-44_wifi_one_spot_100hz.md).
- The speakers could play only about as loud as the noise at the phone (0.8 to 1.2 times, against 4.2 in the
  first 800 Hz hold). The hold failed twice with "did not hear the left speaker", and passed the third time
  (15% unexplained).
- Over every 0.3 s of the recording with the speakers silent, the tone held within about -57 to -51 dB
  (2nd to 98th percentile). One reading fell to -61 just before cancelling started.
- axel said a TV was on in the other room. Other sound from 130 Hz to 2 kHz came and went, mostly 8 to 20 dB
  under the tone, and did not move with the tone's level (correlation 0.07), so the TV is unlikely to be why.
- The speakers sounded 42% different at another level.
- Cancelling started and was stopped: "the noise seemed to grow".

## Conclusion
No result on Wi-Fi either way. The likely causes are a tone too loud for the MacBook speakers, perhaps with
a level that wavered; neither is shown.

## Decision
`repeat`, with the tone at about a third of the level, one source only.

## Notes
Not backed up (`tools/backup_recordings.py backup`).
