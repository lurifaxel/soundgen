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

Meaningful noise cancellation has **not** been shown on hardware.

The hardware results so far are not valid. A bug in the tone generator restarted the phase at
every audio block, so a 180 Hz source played at 172 Hz and the anti-tone at 188 Hz. Two different
notes cannot cancel. Reductions seen in those runs (up to about 9 dB in single runs, about 5 dB
repeatably) say nothing about what the rig can do. The bug is fixed and tested; the rig has not
been rerun since.

It went unnoticed because the checks compared one measurement with another and never checked that
the speaker produced the requested tone.

A new controller solves for the anti-tone instead of searching for it. In a
[simulation](src/phone_loop_sim.py) of the phone loop it reduces the tone by about 30 dB, given
a shared clock, a quiet microphone and speaker clocks within about 0.01 Hz of each other. It
fails when they are further apart. That is a model, not a measurement.
See the [decision record](docs/adrs/0002-phasor-controller.md).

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
