# Noise Cancelling POC (CLI)

Minimal Python CLI for validating narrowband active noise cancellation in one local point.

## What it does

- Lists audio devices.
- Measures round-trip latency using a pulse.
- Runs a low-frequency test tone (80–300 Hz suggested).
- Records microphone input during playback.
- Applies anti-tone cancellation with manual phase/amplitude and optional adaptive NLMS-style updates.
- Saves run artifacts: config + latency + WAVs + dB report.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

List audio devices:

```bash
python src/noise_canceller.py --list-devices
```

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

Artifacts are saved under `runs/<timestamp>/`:

- `report.json`
- `mic_recording.wav`
- `speaker_output.wav`

## Notes

- Built for macOS first, but it can run on other OSes supported by PortAudio.
- For best results use wired speaker + external USB mic in fixed geometry.
- Start with stable single-frequency tone before broader-band ambitions.
