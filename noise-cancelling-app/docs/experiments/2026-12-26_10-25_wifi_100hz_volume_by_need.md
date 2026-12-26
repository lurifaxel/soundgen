# One spot, 100 Hz room tone over Wi-Fi: the app raises the volume itself

Written afterwards, from the saved results. Run by axel on the Mac (10:25 UTC), code at PR 153.

## Setup

`first_run.py --no-camera --one-ear --max-tones 1`, no `--max-volume`. Phone over Wi-Fi with the web page.
Room tone at 100.01 Hz. Session `20261226-102555-945681`. A first start (`20261226-102538-544364`)
was interrupted before measuring anything.

## Results

- Started at volume 40. The first hold failed: "the phone did not hear the left speaker".
- A later hold showed reach 1.29 (below 1.5), so the app turned the Mac up from 40 to 53 and measured again.
- **16.0 dB** quieter at the phone (readings 25.0, 13.5, 15.6), passes 6 dB. Expected at most 15 dB.
- Command share 0.37. No audio stalls.
- Speakers sounded 23% (at 40) and 18% (at 53) different at another level; paths changed 11% during the run.

## Reading

The automatic raise works on the real Mac, and 53 did as well as the hand-set 60 (15.8 dB,
`2026-12-26_10-11_wifi_one_spot_100hz_volume_60.md`). One run each, so the two are not told apart.

## Decision

`promote`: keep the volume following the measured need.
