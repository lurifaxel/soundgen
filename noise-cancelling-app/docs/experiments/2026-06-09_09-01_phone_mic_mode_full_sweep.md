# Experiment: Phone Mic Mode Full 7-Source Sweep

## Status
- `done`
- Start time: 2026-06-09:09-01-22
- End time:   2026-06-09:09-02-50

## Purpose
Re-run the Android mic mode explorer across the full 7-source list on the real device to confirm whether the 2026-06-09 08:25 conclusion (`default` wins for tone pickup) holds, and to detect ranking stability across the modes the prior run skipped.

## Hypothesis
If the explorer has the readiness and source-confirmation gates from 2026-06-08 in place, then the full 7-source ranking should be stable and `default` should remain the best or near-best for tone pickup in this room and placement.

## Control
- Device: `LGH8706faf5147` (LG H870, lucye_global_com)
- Phone app on `phone-noise-source` screen, `audio_primed=true`
- Mac output: `MacBook Pro Speakers` (device 2), system volume 70
- Tone: 180 Hz sine, amplitude 0.04, 0.5 s warmup, 1.5 s measure window
- Same explorer, same `--capture-sec 0.5`, same `--wait-sec 10`
- Same room, same phone placement, same speaker placement as 2026-06-09 08:25 run

## Variable
The requested `active_mic_config.audio_source` for each of the 7 Android `MediaRecorder.AudioSource` values, in iteration order.

## Primary Metric
`tone_delta_db` per source at 180 Hz.

## Stop Condition
Stop after one full successful 7-source sweep, or fail fast if any source times out waiting for `active_mic_config` confirmation.

## Setup
- Control path: `scripts/prepare_phone_testbed.py` (all checks green)
- Tone path: `MacBook Pro Speakers` (device 2)
- Mic path: Android phone mic via Expo `expo-audio`
- Explorer: `scripts/run_phone_mic_mode_explorer.py`
- Commit hash: pending

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_mic_mode_explorer.py --capture-sec 0.5 --wait-sec 10`

## Expected Failure Mode
A non-default source either fails to take effect (server still reports `default`), or its tone delta is so much worse that it pulls the ranking around.

## Artifacts
- `runs/phone_mic_mode_explorer/20260609-090211_phone_mic_mode_explorer/report.json`
- `runs/phone_mic_mode_explorer/20260609-090211_phone_mic_mode_explorer/config.json`
- `runs/phone_mic_mode_explorer/20260609-090211_phone_mic_mode_explorer/phone_mic_samples.jsonl`
- per-mode raw WAVs under `report.json/prep/.../phone_raw_audio/`

## Results

Source-confirmation gate (did the app actually switch?):
- `default`, `unprocessed`, `voice_recognition`, `voice_communication`, `voice_performance`: all confirmed active.
- `mic`, `camcorder`: timed out waiting for the source to become active. The app stayed on the previous source (`voice_performance`) and did not fall back to `default`. The gate caught them and the tone probe was skipped.

Tone-delta ranking on the 5 supported sources (180 Hz, MacBook Pro Speakers, amplitude 0.04, volume 70):

| source               | active                | tone_rms (dBFS) | tone_tone (dBFS) | tone_delta (dB) | visible (>= 6 dB) |
|----------------------|-----------------------|-----------------|------------------|-----------------|-------------------|
| **default**          | default               | -41.0           | -81.9            | **+22.1**       | yes               |
| voice_communication  | voice_communication   | -46.0           | -83.4            | +10.7           | yes               |
| voice_performance    | voice_performance     | -61.9           | -98.8            | -5.1            | no                |
| voice_recognition    | voice_recognition     | -62.5           | -104.9           | -12.1           | no                |
| unprocessed          | unprocessed           | -56.8           | -103.3           | -27.5           | no                |
| mic                  | voice_performance     | -               | -                | n/a             | n/a (rejected)    |
| camcorder            | voice_performance     | -               | -                | n/a             | n/a (rejected)    |

Effect toggles are not the explanation: `audio_effects` in the captured heartbeat is `{agc_enabled: false, ns_enabled: false, aec_enabled: false}` for every source. The ranking is driven by the source selection itself, not by app-level AGC/NS.

## Conclusion
- The 2026-06-09 08:25 conclusion that `default` is the safest choice for tone pickup is confirmed: it is the only source with a tone delta above +20 dB and is the clear winner.
- `voice_communication` is a real second-best (+10.7 dB, above the 6 dB visibility threshold). It is the only other source worth keeping in mind if `default` ever becomes unstable.
- The non-default `voice_*` modes are not a free upgrade and `unprocessed` is the worst of the supported sources for this room and placement.
- The phone rejects `mic` and `camcorder` as audio sources (the app falls back to the previous source). These should be removed from the explorer's default list to keep the next run deterministic.

## Decision
Lock `default` as the chosen Android mic source for ANC runs in this room. Keep `voice_communication` in the explorer as a fallback. Remove `mic` and `camcorder` from the default `AUDIO_SOURCES` list since the phone does not support them.

## Next Step
Move on to source placement / volume tuning, since further mic-mode work in this room is not productive. Optionally re-run the source authority diagnostic with `default` to refresh the JBL/Mac authority number for the 180 Hz run.
