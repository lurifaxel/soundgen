# Noise Cancelling Runbook

Setup and run commands for the hardware rig. Run all commands from the `noise-cancelling-app/` directory. For an overview, see the [README](../README.md).

Ideal outcome: Mac and Android app that uses noise cancelling to meaningfully reduces noise levels for the user whilst at their computer.

Important workflow point:
- Work on improving the noise cancelling mechanism must be quantifiable and repeatable so that agents can work on improving it on their own. Inspiration from [OpenAI Codex Iterate on Difficult Problems-article](https://developers.openai.com/codex/use-cases/iterate-on-difficult-problems).
- Evaluating the noise cancelling must also be easy and convenient to do for human users

Repo split:
- `src/`, `scripts/`, `tests/`: existing MacBook Python prototype and benchmarks
- `mobile/phone-noise-source/`: React Native phone app that plays the external tone source
- `protocol/`: shared JSON schemas for phone commands and run artifacts

## Prerequisites

Before starting the GUI, the phone app, or any experiment run, make sure the runtime prerequisites are already set up.

### Mac prototype / GUI / experiments

- Activate `.venv`
- Install the Python dependencies
- Make sure the Mac audio devices you plan to use appear in `python src/noise_canceller.py --list-devices`
- For the room-noise source, use the exact external speaker name shown by `--list-devices` if it is connected. In the current JBL/Mac/phone experiments that source is usually `JBL Flip 5`.
- Use the same Mac output/input device pair consistently for the demo or experiment you are about to run

### Android phone app

- Use a supported Node version: `20.19.4`, `22.13.0`, `24.3.0`, or a newer version in one of those supported lines
- Load `nvm` if needed and run `nvm use` in `mobile/phone-noise-source`
- Make sure `adb` and the Android SDK are on `PATH`
- Enable `USB debugging` on the phone and accept the RSA prompt
- Use a dev/standalone build on the phone, not Expo Go

### Phone-to-Mac demo path

- Decide whether you are using `adb reverse` with `http://127.0.0.1:8765` or a LAN URL
- If using `adb reverse`, run `adb reverse tcp:8765 tcp:8765` before the phone connects
- Make sure the phone app is on the expected screen before starting the run
- Make sure the Mac phone server or measurement runner is already running before the phone tries to connect
- The GUI device dropdowns are Mac audio devices only; the phone itself is controlled over the server URL, not selected as an audio device
- The GUI and the phone-runner now share a preflight check that verifies `adb`, `adb reverse`, the phone app foreground screen, and the phone heartbeat before a run is allowed to proceed
- For a deterministic one-shot prep of the whole testbed, run `./.venv/bin/python scripts/prepare_phone_testbed.py` before the experiment. It routes the Mac output, configures `adb reverse`, starts or reuses the phone server and Metro, launches the Android dev client, enables the mic meter, and verifies the phone heartbeat before you start the real test. If you need repeatable phone loudness, pass `--phone-media-volume-steps-from-min N`; that controls Android `STREAM_MUSIC`, which may sync with the JBL over Bluetooth absolute volume, but it is not a guaranteed direct JBL hardware-volume control.
- For a deterministic phone reload after changing the React Native app, run `./.venv/bin/python scripts/reload_phone_testbed.py`. It reuses the same prep flow but forces a clean Metro cache so the phone picks up JS changes predictably.
- For the one-command phone/Mac experiment path, run `./.venv/bin/python scripts/run_phone_experiment.py --source-output-device <id> --anti-output-device <id> -- <experiment command>`. It prepares the testbed, runs the authority diagnostic, executes the experiment command, and prints a short final summary from the produced `report.json`.

### Recommended phone/Mac runs

The scripts accept either device indices or device names. They now fail fast if the source and anti output resolve to the same physical device.

For the quiet health diagnostic that we use as the default loudness check, run:

```bash
./.venv/bin/python scripts/run_phone_source_authority.py \
  --health-diagnostic \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --health-frequency-hz 140 \
  --source-amplitude 0.06 \
  --anti-amplitude 0.018
```

That checks the phone-visible source and anti paths at the quieter baseline and writes `config.json`, `report.json`, the phone samples, the WAV waveforms, and the full SVG summary under `runs/phone_source_authority/`.

For the LG `default`-source cancellation baseline, use:

```bash
./.venv/bin/python scripts/run_lg_default_source_cancellation_baseline.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That runs deterministic prep, then a continuous 180 Hz quiet-spot baseline with a separate source-only control window. It writes the prep report, the quiet-spot report, and the repeatability summary under `runs/lg_default_source_cancellation_baseline/`.

For the repeatable LG acceptance benchmark, use:

```bash
./.venv/bin/python scripts/run_lg_default_acceptance_benchmark.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That runs the canonical LG baseline multiple times and writes an aggregate report under `runs/lg_default_acceptance_benchmark/`.

For paired algorithm learning, use the new frozen-vs-predictive trial:

```bash
./.venv/bin/python scripts/run_phone_140hz_learning_trial.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That command runs the quiet health diagnostic once, then executes the `140 Hz` quiet-spot search twice with the same authority seed: first as a frozen baseline and then as a predictive hold. It also replays the predictive controller offline from the saved telemetry and writes the paired comparison under `runs/phone_140hz_learning_trial/`.

For the lighter single predictive `140 Hz` run, use the shortcut launcher:

```bash
./.venv/bin/python scripts/run_phone_predictive_140hz.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That is the simplest entry point for the predictive/adaptive path on a static `140 Hz` tone when you just want one bounded predictive run. It runs the deterministic prep, the quiet health diagnostic, and the predictive quiet-spot experiment as one bounded command, writing its artifacts under `runs/phone_predictive_140hz/`.

For the bounded `180 Hz` tracking follow-up after the hold-collapse test, use:

```bash
./.venv/bin/python scripts/run_phone_predictive_180hz.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That is the narrow tracking pass for the current `180 Hz` objective. It keeps the search centered on the trimmed-sweep candidate, uses the deterministic prep, and then runs a predictive hold with small scheduled adjustments so the null can be re-centered during a longer window. Its artifacts are written under `runs/phone_predictive_180hz/`. If you want the separate loudness/authority check first, run `scripts/run_phone_source_authority.py --health-diagnostic` on its own instead of bundling it into the tracker.

For the deterministic raw-audio null sweep that compares `140 Hz` and `180 Hz`, use:

```bash
./.venv/bin/python scripts/run_phone_sine_null_sweep.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers"
```

That command runs a dedicated prep at `127.0.0.1:8766`, keeps the Mac source and anti geometry fixed, uses raw phone audio for the baseline, authority, and best retest windows, and uses phone telemetry for the dense phase/gain grid so the loud candidate loop stays bounded. The main report is written under `runs/phone_sine_null_sweep/` and the selected phone WAV artifacts live under the prep run directory.

If you only want to verify the raw-audio upload path, run the separate upload diagnostic instead of the full sweep:

```bash
./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py
```

That command uses the same deterministic prep, arms a short bounded mic capture, and checks that the phone writes a WAV plus metadata file under `runs/phone_raw_audio_upload_check/` without starting a loud sweep. Use it when the phone app or raw-capture glue changes; do not use the full sweep as an upload test.

If you want to keep the JBL speaker awake while you work without a constant tone, run the quiet keep-alive loop:

```bash
./.venv/bin/python scripts/run_jbl_keepalive.py \
  --output-device "JBL Flip 5"
```

That plays a very quiet 2 second burst every 5 minutes for a bounded run and writes a short report under `runs/jbl_keepalive/`. Increase `--cycles` if you want a longer maintenance window.

If you want to manage it as a background process, use the wrapper:

```bash
./.venv/bin/python scripts/jbl_keepalive_ctl.py start --output-device "JBL Flip 5"
./.venv/bin/python scripts/jbl_keepalive_ctl.py status
./.venv/bin/python scripts/jbl_keepalive_ctl.py stop
```

The wrapper writes its state and PID file under `runs/jbl_keepalive/`, so you can start it once, leave it running, and stop it later without guessing the process ID.

For the 1x5x1 on-device smoke for the new `expo-pcm-mic-source` Android module (ADR 0001), rebuild the dev client first, then run the smoke or the gated integration test:

```bash
cd mobile/phone-noise-source && npx expo run:android
cd ../..
./.venv/bin/python scripts/run_pcm_mic_source_smoke.py \
  --output-dir runs/pcm_mic_source_smoke
# or, via pytest:
ANC_RUN_PHONE_INTEGRATION=1 ./.venv/bin/python -m pytest \
  tests/test_pcm_mic_source_integration.py -v -s
```

The script arms a ~1s raw capture per `MediaRecorder.AudioSource` (`default`, `unprocessed`, `voice_recognition`, `voice_communication`, `voice_performance`) on the LG H870, waits for each WAV to upload, and writes a per-run `report.json` plus the artifacts. The pytest variant asserts the WAV decodes, the label carries the source name, and the RMS is above a 1e-4 silence floor. The default `pytest tests/` does not need the phone; the integration test is gated behind `ANC_RUN_PHONE_INTEGRATION=1`.

## What it does

- Lists audio devices.
- Measures round-trip latency using a pulse.
- Runs a low-frequency test tone (80–300 Hz suggested).
- Records microphone input during playback.
- Applies anti-tone cancellation with manual phase/amplitude and optional adaptive NLMS-style updates.
- Supports realtime cancellation mode (`--mode realtime`) that listens to ambient audio and attempts broadband cancellation using an adaptive FIR/NLMS controller.
- Saves run artifacts: config + latency + WAVs + dB report.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If you want Codex to run the tone tests against the actual audio hardware devices, start it with `-s danger-full-access -a on-request` so it can access the Mac audio devices used by the input/output tone path.

## Usage

Launch the desktop control panel:

```bash
./.venv/bin/python src/noise_canceller.py --gui
```

The GUI gives you:

- separate start/stop controls for test noise and ANC
- sliders for tone, amplitude, phase, filter length, leak, output limit, and timing
- checkboxes for LMS, tone calibration, and continuous tone online tuning
- device selectors for input/output routing
- a speaker source probe card that lets you pick an output device, set tone volume and Mac output volume, and read the phone-side dB delta

The probe uses three loudness controls:

- `Tone volume` changes the generated tone amplitude before playback.
- For JBL source runs, this is the source loudness knob. It maps to the generated `--source-amplitude`.
- `Mac output volume` changes the macOS system output level before the tone reaches the selected speaker.
- `Phone media volume` is the Android media stream volume on the connected phone. It is set by the prep script or `scripts/set_phone_media_volume.py`, and may track the JBL if Bluetooth absolute volume is active.
- The probe report shows the absolute phone-side `rms_mean_dbfs` and `tone_mag_mean_dbfs`, plus the delta against ambient.
- The probe also enables the phone mic meter automatically before measuring and disables it afterward.
- The probe measures the exact requested frequency bin, not the generic low-frequency fallback, so the `tone delta` reflects the selected probe tone.

For the actual source scripts:

- `--source-amplitude` is the JBL source tone level.
- `--mac-output-volume` is the Mac system loudness used by the speaker probe.
- `--phone-media-volume-steps-from-min` sets Android media volume steps from minimum during prep, when enabled.
- Use these together when you want the source to be audible and the phone-side dB result to be meaningful.

It also has a phone-tone control card:

- start the local phone server
- send `play_tone` / `stop` commands to the connected phone
- tune the phone tone frequency, amplitude, duration, and server URL from the same window

On launch, the GUI pre-fills the localhost phone URL, starts the phone server, and prepares the phone demo without emitting audio yet.
It also tries `adb reverse tcp:8765 tcp:8765` and `adb reverse tcp:8081 tcp:8081` automatically on startup and again before it talks to the phone, so the USB-reverse path is ready when a device is attached.
If an Android device is attached, it also starts the phone app Metro server and launches the dev-client URL automatically so the phone lands on the actual app screen instead of the Expo launcher.
It also runs the shared phone preflight so you can see whether the phone app is on the expected screen and whether the phone heartbeat is present.
Once that preflight passes, use `Play tone` and `Start ANC` explicitly to start the phone source and the Mac cancellation path.

For the phone-based demo, keep the ANC mode on `Phone ref`. That mode uses the phone server's current `play_tone` command as the cancellation reference, so you can start and stop both the tone and the cancellation from the GUI.

List audio devices:

```bash
python src/noise_canceller.py --list-devices
```

Start a synthetic noise source first (for repeatable realtime ANC testing):

```bash
python src/noise_generator.py \
  --output-device 2 \
  --mode blend \
  --blend 0.65 \
  --amplitude 0.2 \
  --seed 123 \
  --repeat-seconds 5 \
  --lfo-hz 0.2 \
  --lfo-depth 0.35 \
  --duration 60
```

Tips for varying the noise each run:

- Change `--seed` (or omit it entirely for fresh random noise).
- Change `--mode` (`white`, `pink`, `blend`) and `--blend`.
- Set `--repeat-seconds > 0` to make a repeating pattern.
- Adjust `--lfo-hz` / `--lfo-depth` to create slowly changing intensity over time.

Run a measurement/cancellation trial:

```bash
python src/noise_canceller.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 10 \
  --anti-phase 180 \
  --anti-amp 0.12
```

For a single-session tone demo that continuously adapts phase/amplitude as it listens, add:

```bash
python src/noise_canceller.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 10 \
  --calibrate-tone-phase \
  --tone-online-window-sec 0.5 \
  --tone-online-tune
```

For a mic-driven narrowband canceller that auto-locks onto the strongest tone before it starts cancelling, use:

```bash
python src/noise_canceller.py \
  --mode tone_track \
  --input-device 1 \
  --output-device 2 \
  --duration 10 \
  --tone-lock-analysis-sec 0.75 \
  --tone-online-tune
```

This mode listens to the mic first, estimates the dominant tone, and then starts the anti-tone with that frequency already locked in.

For the optional phone-reference mode, which is separate from the JBL/Mac quiet-spot learning loop, use:

```bash
python src/noise_canceller.py \
  --mode phone_reference \
  --input-device 1 \
  --output-device 2 \
  --phone-server-url http://127.0.0.1:8765
```

Start the controller first, then start the phone runner so the controller can wait for the live `play_tone` command and fetch the exact reference WAV. Use this only when you intentionally want the phone to be the reference source; it is not part of the quiet-spot learning trial.

For a slower, more intuitive search that tries neighboring phase/amplitude settings and keeps only improvements, use:

```bash
python src/noise_canceller.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 10 \
  --calibrate-tone-phase \
  --tone-hillclimb
```

By default the hill-climb now scores each candidate over multiple after-windows so it is less likely to chase a lucky short probe. You can tune that with:

```bash
--tone-hillclimb-window-count 3 \
--tone-hillclimb-window-sec 0.5
```

To run the same locked tone eval several times and collect a repeatability summary, use the helper script:

```bash
python scripts/run_mac_tone_repeatability.py \
  --input-device 1 \
  --output-device 2 \
  --runs 3
```

It writes one `report.json` and one `tone_summary.svg` per attempt, plus a top-level `summary.json` in `runs/mac_tone_repeatability/`.

To compare the no-cancel baseline, hill-climb baseline, and a conservative path-aware candidate in one command, use:

```bash
python scripts/run_mac_tone_benchmark.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 8 \
  --repeats 2
```

It first captures a secondary-path probe, then runs the three tone trials in separate subdirs and writes `runs/mac_tone_benchmark/summary.json`.
The benchmark marks the path-aware candidate as accepted only if it beats hill-climb on verified reduction and does not amplify the tone.

To run the phone-source measurement benchmark end to end, use:

```bash
python scripts/run_phone_noise_lab_measurement.py \
  --input-device 1 \
  --sample-rate 48000 \
  --frequency-hz 120 \
  --tone-amplitude 0.2
```

For a quick flow check, use:

```bash
python scripts/run_phone_noise_lab_measurement.py \
  --quick \
  --input-device 1 \
  --public-base-url http://127.0.0.1:8765
```

That script starts the local Mac control server, tells the phone app to play a 120 Hz tone, records the Mac mic, and writes a run directory with:

- `config.json`
- `phone_command_log.jsonl`
- `mic_recording.wav`
- `run_manifest.json`
- `report.json`
- `phone_noise_lab_summary.svg`

Phone app note:
- The `mobile/phone-noise-source/` app is meant to be installed as a dev/standalone build on the phone so the local-network and cleartext HTTP settings take effect.
- The phone app defaults to `http://127.0.0.1:8765` for the common `adb reverse` path. It now primes audio automatically on launch, so you usually only need to paste the Mac server URL if you are using Wi-Fi instead.
- The phone app heartbeat includes phone-mic RMS/peak dBFS and a low-frequency estimate from roughly `40-260 Hz`; the quiet-spot runner can use that estimate instead of a hand-entered target frequency.
- See [mobile/phone-noise-source/README.md](../mobile/phone-noise-source/README.md) for the Android build prerequisites, including Android Studio, SDK paths, `adb`, and the Java runtime requirement.
- If you are connected by USB debugging and do not want to rely on Wi-Fi, run `adb reverse tcp:8765 tcp:8765` on the Mac and use `--public-base-url http://127.0.0.1:8765` with the measurement runner.

To run the JBL/MacBook/phone quiet-spot search without telling the optimizer the source tone, use phone-estimated frequency search:

```bash
python scripts/run_phone_quiet_spot_search.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 80 \
  --source-amplitude 0.06 \
  --search-frequencies-hz auto \
  --search-mode adaptive \
  --interleave-control \
  --final-hold-sec 10 \
  --final-control-sec 10
```

The JBL source frequency in that command is the experiment fixture. The anti-noise search grid is centered from the phone mic's low-frequency estimate after source warmup, then candidates are scored against local source-only controls.

If you have already measured the speaker-to-phone secondary path, you can seed the quiet-spot search with it:

```bash
python scripts/run_phone_quiet_spot_search.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.06 \
  --search-frequencies-hz auto \
  --search-mode adaptive \
  --interleave-control \
  --secondary-path-ir runs/<timestamp>/secondary_path_ir.npy \
  --secondary-path-report runs/<timestamp>/secondary_path_report.json \
  --final-hold-sec 10 \
  --final-control-sec 10
```

That keeps the same phone-guided search, but starts from a phase/amplitude seed derived from the measured secondary path instead of a blind anti-tone guess.

To run the full proof suite for the target frequencies, use:

```bash
python scripts/run_phone_quiet_spot_suite.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --server-url http://127.0.0.1:8765
```

The suite runs `80`, `140`, and `200 Hz`, writes one run directory per frequency, and exits successfully only if all three pass the `10 dB` for `10s` success gate.

Before a long quiet-spot search, check whether the MacBook speaker has enough acoustic authority at the phone mic compared with the JBL source:

```bash
python scripts/run_phone_source_authority.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --server-url http://127.0.0.1:8765
```

This measures ambient, JBL-only, and MacBook-only levels at `80`, `140`, and `200 Hz`. If MacBook-only is much lower than JBL-only at the phone, change placement or output routing before running the proof suite.

Use `--quick` when you mainly want to verify the flow or compare rough settings. Use a longer run when the result looks noisy, the phone or Mac setup is moving around, or you want a more stable read on the tone-frequency reduction.

For a longer, more ear-friendly check, use `--listen`:

```bash
python scripts/run_phone_noise_lab_measurement.py \
  --listen \
  --input-device 1 \
  --public-base-url http://127.0.0.1:8765
```

That defaults to roughly `1.5s` pre-tone, `10.0s` tone, and `1.5s` post-tone unless you override those values.

To measure the speaker-to-mic secondary path directly, run the probe mode:

```bash
python src/noise_canceller.py \
  --mode secondary_path_probe \
  --input-device 1 \
  --output-device 2 \
  --secondary-path-probe-type chirp \
  --secondary-path-probe-duration 1.5 \
  --secondary-path-probe-amplitude 0.08
```

It writes `speaker_probe.wav`, `mic_probe.wav`, `secondary_path_ir.npy`, `secondary_path_report.json`, and `secondary_path_summary.svg`.

If you already have a measured secondary-path IR, feed it into tone mode with:

```bash
python src/noise_canceller.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 10 \
  --tone-secondary-path-ir runs/<timestamp>/secondary_path_ir.npy \
  --tone-path-aware \
  --tone-hillclimb
```

For a human-listenable A/B/A check, keep the same 8-second tone window but gate the anti-tone on for 2 seconds, off for 2 seconds, then on again for the last 2 seconds:

```bash
python src/noise_canceller.py \
  --input-device 1 \
  --output-device 2 \
  --freq 120 \
  --duration 8 \
  --calibrate-tone-phase \
  --tone-secondary-path-ir runs/<timestamp>/secondary_path_ir.npy \
  --tone-path-aware \
  --tone-anti-gate-start-sec 2 \
  --tone-anti-gate-period-sec 2 \
  --disable-lms
```

Run realtime ambient cancellation attempt:

```bash
python src/noise_canceller.py \
  --mode realtime \
  --input-device 1 \
  --output-device 2 \
  --duration 20 \
  --realtime-filter-len 256 \
  --realtime-output-limit 0.4
```

Artifacts are saved under `runs/<timestamp>/`:

- `report.json`
- `tone_summary.svg` for tone runs and probe attempts, including hill-climb and sweep candidates
- `tone_hillclimb/*` for hill-climb probe artifacts and candidate run folders
- `mic_recording.wav`
- `speaker_output.wav`
- `realtime_mic.wav` (realtime mode)
- `realtime_speaker.wav` (realtime mode)

## Notes

- Built for macOS first, but it can run on other OSes supported by PortAudio.
- For best results use wired speaker + external USB mic in fixed geometry.
- Start with stable single-frequency tone before broader-band ambitions.
- The phone-source app is intended to be opened on the phone and pointed at the Mac server URL on the local Wi-Fi network.

## Solve-and-track controller

This controller measures the source, plays one small probe tone, solves for the anti-tone and then tracks drift. It needs the current phone app (reload it with `scripts/reload_phone_testbed.py`). It has been run at 180 Hz on a Pixel 10 with a JBL Flip 6. To check a result against raw audio, run `python scripts/verify_phone_solve.py`; to check the speakers' clock difference first, run `python scripts/run_speaker_clock_check.py`.

```bash
python scripts/prepare_phone_testbed.py
python scripts/run_phone_solve.py \
  --source-output-device "JBL Flip 6" \
  --anti-output-device "MacBook Pro Speakers"
```

The report is written under `runs/phone_solve/`. To compare changes without hardware, run `python src/phone_loop_sim.py`.

Before the first run, record the phone mic with only the source playing, then only the anti-tone, and check that both show a single peak at the requested frequency.

## A hum with overtones

`scripts/run_phone_solve_harmonics.py` cancels several tones at once, one solver per tone. It plays the hum itself. It needs the phone app from the same commit (reload it with `scripts/reload_phone_testbed.py`). It has not been run on hardware yet.

```bash
python scripts/run_phone_solve_harmonics.py \
  --source-output-device "JBL Flip 6" \
  --anti-output-device "MacBook Pro Speakers" \
  --frequencies-hz 180,360,540 \
  --verify
```

`--verify` holds the result and records raw phone audio with the anti-tone on, off and on. If the phone server runs from another checkout, pass `--server-root`. To simulate, run `python src/harmonic_sim.py`.

## Simulation + test loop (train → evaluate → improve)

To make ANC logic improvement repeatable and automatable without depending on physical hardware every run, this repo now includes an offline simulator and test suite.

Run deterministic simulation once:

```bash
python src/anc_simulation.py --seed 123
```

Run automated tests:

```bash
pytest tests/test_anc_simulation.py
```

Run parameter search loop (automatable for agent iterations):

```bash
python tests/optimize_sim.py
```

This writes `runs/sim_optimization.json` with top-performing parameter sets by robust score across a fixed train/validation scenario matrix. The current benchmark covers:

- white noise
- pink noise
- brown noise
- bursty/transient noise

The optimizer now ranks controllers by mean, median, worst-case, and stability across those scenarios, then only narrows the search after a healthy broad run.

Validated benchmark snapshot from the latest run:

- best controller: `filter_len=64`, `step_size=0.03`, `leak=1e-5`, `output_limit=1.0`
- train robust score: `14.20`
- validation robust score: `14.65`
- validation worst case: `9.82 dB`

An agent can repeatedly:
1. modify adaptation logic,
2. run `pytest`,
3. run `python tests/optimize_sim.py`,
4. compare best reduction metrics over time.

Important: the live modes and the offline simulator do not share one adaptive controller, so a simulation result does not carry over to live cancellation by itself.

| Path | Adaptive controller |
| --- | --- |
| `phone_reference` mode | `src/adaptive_controller.py` |
| `realtime` mode | `nlms`, `rls` and `ap` use `src/padasip_controller.py`; other values use a loop inside `src/noise_canceller.py` |
| offline simulation | `padasip_*` values use `src/padasip_controller.py`; `builtin` uses a filtered-x loop inside `src/anc_simulation.py` |

## Theory artifact (beginner-friendly)

If you want a readable explanation of the concepts/abbreviations and where they apply in this repo, open:

- [anc_theory_guide.html](anc_theory_guide.html)
