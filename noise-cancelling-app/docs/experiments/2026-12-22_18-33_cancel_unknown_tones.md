# Experiment: find and cancel several unknown tones

## Status
- `done`
- Start time: 2026-12-22:18-33-00
- End time:   2026-12-22:19-48-00

- four-tone run: 2 min 30 s
- hum runs, including one spoiled run: about 25 min
- watch and room runs: about 10 min

## Purpose
Move from one known tone to noise the controller is not told about.

## Hypothesis
If the controller detects the tones itself and runs one solver per tone, the 50 to 2000 Hz level at the phone will drop by at least 10 dB for a tonal noise.

## Control
Phone, speakers, placement, Mac volume 100.

## Variable
The noise: four sines; a 100 Hz hum with harmonics and hiss (`scripts/make_hum_wav.py`) at two levels; tones added mid-run; the room alone.

## Primary Metric
Reduction of the 50 to 2000 Hz level in raw phone audio.

## Stop Condition
Stop a variant once its failure or success is explained.

## Setup
Same devices and placement as the single-tone sweep.

- Commit hash: `cafd2ae` onwards; fixes were made between runs (see the git log for 2026-12-22)

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_quiet.py --source-wav hum.wav --source-peak 0.07 --max-tones 8 --max-anti-amplitude 0.2 --solve-sec 80 --hold-sec 40 --change-gain 1.5`

Other variants use `--source-tones`, `--add-tones` with `--watch-sec`, or no source at all.

## Procedure
Record the noise, detect tones, solve and track, then record with the anti-tones held, off, and held again.

## Expected Failure Mode
Missed or false tones, or tones that get louder.

## Artifacts
- `runs/quiet/20261222-*/report.json`

## Results
| Noise | Tones found | 50 to 2000 Hz reduction (on / on) | Per tone |
|---|---|---|---|
| 120, 180, 250, 350 Hz | all four | 26.1 / 25.0 dB | 31 to 57 dB |
| Hum, peak 0.15 | 100 to 500 Hz | 12.3 to 13.9 dB | 100 Hz only 12 to 14 dB |
| Hum, peak 0.07 | 100 to 500 Hz | 28.0 / 25.3 dB, 26.7 dB after holding | 25 to 49 dB |
| 150, 270 Hz plus 330, 440 Hz mid-run | both new tones added | about 10 dB lower once added | new tones 20 to 30 dB |
| Room alone, first version | five weak, intermittent | made louder, up to 21 dB on one tone | failure |
| Room alone, with safeguards | three very weak | nothing played | correct |

Changing the hum mid-run (1.5 times louder and shifted in time): the first version restarted calibration on all tones and took about 70 s. After keeping the learned speaker path, the half-level run recovered within about 8 s without restarting.

Ten-minute hold on the half-level hum (`20261222-192619`): no tone restarted calibration, and the 50 to 2000 Hz level was 26.7 dB down at the end. Telemetry median reduction per tone 29 to 46 dB, 5th percentile 21 to 32 dB.

Faster loop (`--settle-sec 0.6 --margin-sec 1.0`, now the default), two runs on the half-level hum (`20261222-193203`, `20261222-193856`): solved in about 20 s instead of 40; 28.5 and 22.9 dB down after holding 40 s and 240 s; no restarts while holding. After the mid-run change the first recovered without restarts in about 10 s; in the second, the 200 and 300 Hz tones restarted once and took about 30 s.

With five failing readings required before a restart (now set in `run_quiet.py`), two further runs (`20261222-194515` louder by 1.5, `20261222-194802` quieter by 0.6) corrected every tone in about 10 s without restarting.

One run is excluded (`20261222-184557`): a test suite sent commands to the live phone server during it, and the phone gave no readings for 54 s.

## Decision
- `promote`

## Conclusion
Tonal noise is found and cancelled without telling the controller the frequencies. At the higher hum level the MacBook speaker cannot produce enough 100 Hz, which limits the whole result. Hiss is not cancelled and sets the floor. Quiet, unsteady room noise must be left alone, and now is.

## Next Step
Measure how far the quiet area extends (needs the phone moved).

## Notes
In the first hum-with-change run, amplitude climbed slowly on several tones while 100 Hz was at its limit; a speaker limiter is the likely cause but was not measured directly. The watch run also added a 66 Hz tone that was not played, and showed brief jumps in the 150 Hz level.
