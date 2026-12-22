# Noise Cancelling Experiments

Can a laptop speaker cancel a tone played by another speaker across a desk, measured by a phone
microphone? This is a proof of concept for that question, built so that every attempt leaves
artifacts that can be replayed and checked.

```mermaid
flowchart LR
    S[Noise source<br>speaker or phone] -->|tone| M((Phone mic))
    A[MacBook speaker<br>anti-tone] -->|cancelling wave| M
    M -->|telemetry and WAV over HTTP| C[Python controller]
    C -->|phase, amplitude, frequency| A
    C --> R[(runs/: config, samples, report)]
    R --> P[Offline replay and gates]
```

## Status

A steady 180 Hz tone has been cancelled at the phone microphone on hardware (2026-12-22, Pixel 10,
JBL Flip 6 source, MacBook speaker anti-tone):

| Measurement | Tone reduction (median) |
| --- | --- |
| Controller telemetry, three runs | 37 to 44 dB |
| Raw audio, anti-tone on / off / on, one run | 35 to 37 dB |

This is one tone at one microphone position with nothing moving. It is not yet general noise
reduction: overall loudness in the recordings did not reliably drop, and how far the quiet spot
extends is unmeasured. Details are in the
[experiment note](docs/experiments/2026-12-22_16-13_first_phasor_solver_runs_180hz.md).

The controller solves for the anti-tone instead of searching for it (see the
[decision record](docs/adrs/0002-phasor-controller.md)). Hardware results from before 2026-12-21
are not valid: the tone generator restarted the phase at every audio block, so the speakers did not
play the requested frequency.

## Quick start (no hardware needed)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/phone_loop_sim.py              # simulate the phone loop
python -m pytest
```

On Linux, install PortAudio and Tk first (`apt install libportaudio2 python3-tk`).

Some tests replay recordings from the hardware rig. The ones they need are committed under
`runs/`. Two further tests need a connected phone and are skipped by default.

## Running on hardware

The rig uses a MacBook, an external speaker and an Android phone. Setup, the GUI and every
experiment command are in the [runbook](docs/runbook.md).

## Layout

| Path | Contents |
| --- | --- |
| `src/` | controller, simulator, GUI |
| `scripts/` | experiment runners and offline replay |
| `mobile/phone-noise-source/` | React Native phone app (tone source and mic telemetry) |
| `protocol/` | JSON schemas for commands and run artifacts |
| `docs/` | runbook, decision records, experiment notes |
