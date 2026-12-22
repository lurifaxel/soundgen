# Speaker clock check at 180 Hz

Question: can `run_phone_solve.py` work with this pair of speakers? ADR 0002 says it fails in simulation above about 0.015 Hz source/anti difference.

Setup: Pixel 10 on the desk about 10 cm from "Huset JBL Flip 6" (source, 44.1 kHz, amplitude 0.04); MacBook Pro speakers (anti, 48 kHz, amplitude 0.04). Nothing moved between phases.

Method: `scripts/run_speaker_clock_check.py`. Each speaker plays 180 Hz alone. A raw phone capture checks for a single peak at 180 Hz. Then the phase of the phone's shared-clock telemetry is fitted against time, giving each speaker's frequency against the phone clock. Source and anti alternate twice.

## Result

| Speaker alone | Strongest peak | Offset from 180 Hz on the phone clock (two rounds) | Level in telemetry | Phase residual RMS |
|---|---|---|---|---|
| JBL (source) | 180.0 Hz, 7 dB above the next peak (46 Hz room noise) | -0.0012, -0.0011 Hz | -40 dBFS | 0.6 to 0.9 deg |
| MacBook (anti) | 180.0 Hz, 33 dB above the next peak | -0.0019, -0.0021 Hz | -27 dBFS | 0.4 to 0.5 deg |

Source minus anti: 0.0008 and 0.0010 Hz, well inside the ADR 0002 limit of about 0.015 Hz. The speakers were measured one after the other, not at the same time.

At equal amplitude the MacBook is about 13 dB louder at the phone, so cancelling needs an anti amplitude near 0.009, within the solver's limit. Next: run `run_phone_solve.py`.
