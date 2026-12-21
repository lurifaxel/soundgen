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

Meaningful noise cancellation is **not** achieved yet.

| What | Result |
| --- | --- |
| Best repeatable tone reduction on hardware (180 Hz sweep) | about 5 dB, against a 6 dB target |
| Longer holds | unstable; some made the tone much louder |
| Promising single runs (for example 9.3 dB) | did not survive a retest |

Much of the work went into not believing results too early: rejecting stale telemetry, comparing
each candidate with a source-only control window, and retesting winners. See the
[experiment lessons](docs/experiments/lessons.md).

## Quick start (no hardware needed)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/anc_simulation.py --seed 123   # offline simulator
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
