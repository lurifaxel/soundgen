# Tone generator restarted its phase every audio block

Setup: Pixel 10 about 10 cm from "Huset JBL Flip 6", MacBook Pro speakers as anti output, 140 Hz health diagnostic.

## Symptom

The diagnostic reported neither speaker visible at 140 Hz. A raw phone capture of a tone played with `sounddevice.play` showed 140 Hz clearly, and the app's live reading of a steady tone was stable at about -41 dBFS.

## Cause

`SineCallback` (`scripts/run_phone_quiet_spot_search.py`) built its phase with a cumulative sum starting at zero on every audio block, so the tone restarted each block. During the failing diagnostic the phone's strongest low frequency was 85 Hz (source) and 230 Hz (anti), not 140 Hz. Introduced in `db8abe0` (2026-06-03).

The same bug was fixed separately on `main` in `f0441ef`, and that version is the one kept.

## Result after the fix

The table was measured with the branch's equivalent fix (`638e2d2`).

| 140 Hz tone delta | 2 s segments before | after |
|---|---|---|
| JBL source | 12.4 dB, not visible | 47.8 dB, visible |
| MacBook anti | 1.1 dB, not visible | 39.2 dB, visible |

## Impact

Runs made with `SineCallback` between 2026-06-03 and this fix may not have played the requested frequency or a stable source/anti phase. Re-measure before using them as baselines.
