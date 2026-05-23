# Noise Cancelling POC

Ideal outcome: Mac and Smartphone apps that activate noise cancelling and meaningfully reduces noise levels for the user.

Important workflow point:
- Work on improving the noise cancelling mechanism must be quantifiable and repeatable so that agents can work on improving it on their own. Inspiration from [OpenAI Codex Iterate on Difficult Problems-article](https://developers.openai.com/codex/use-cases/iterate-on-difficult-problems).
- Evaluating the noise cancelling must also be easy and convenient to do for human users

Milestones in prio order:
- Meaningful noise cancellation in prototype running on Macbook
- Port of prototype to React Native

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
python src/noise_canceller.py --gui
```

The GUI gives you:

- separate start/stop controls for test noise and ANC
- sliders for tone, amplitude, phase, filter length, leak, output limit, and timing
- checkboxes for LMS, tone calibration, and continuous tone online tuning
- device selectors for input/output routing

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

Important: realtime cancellation and offline simulation now share the same adaptive controller implementation in `src/adaptive_controller.py`, so simulation-driven improvements directly apply to live dynamic cancellation behavior.

## Theory artifact (beginner-friendly)

If you want a readable explanation of the concepts/abbreviations and where they apply in this repo, open:

- `docs/anc_theory_guide.html`
