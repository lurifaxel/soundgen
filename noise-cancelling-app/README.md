# Noise Cancelling Experiments

## Goal

**Build a Mac and Android noise-cancelling proof of concept that measurably reduces noise for a
user at their computer.**

Where we are: steady tones are measurably reduced at the phone microphone, with nothing moving.
Not yet shown: that a person sitting at the computer hears less noise. See [Status](#status).

## The question being tested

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

Steady tonal noise, such as a hum, can be found and cancelled at the phone microphone on hardware
(2026-12-22, Pixel 10, JBL Flip 6 playing the noise, MacBook speakers cancelling). The controller
is not told the frequencies. Figures are from raw phone audio, anti-noise on against off.

| Noise | Reduction |
| --- | --- |
| One tone, 80 to 500 Hz | 17 to 47 dB |
| Four tones at once | 25 to 26 dB overall (50 to 2000 Hz) |
| 100 Hz hum with four harmonics and hiss, moderate level | 25 to 28 dB overall |
| The same hum, about twice as loud | 12 to 14 dB overall |

Limits of these hardware results:

- One microphone position, nothing moving. How far the quiet area extends is unmeasured.
- A quiet phone probably does not mean quiet ears. In
  [simulation](docs/experiments/2026-12-23_05-05_simulated_ears.md) the ears gain 0 to 3 dB up to
  150 Hz, and above that they more often get louder.
- Only steady tones. Hiss, speech and sudden sounds are left as they are.
- Bass is limited by the MacBook speakers, which is why the louder hum does worse.
- A new noise is cancelled about 7 to 10 s after it starts, and a change in level within about 7 s.

Details are in the [experiment notes](docs/experiments/2026-12-22_18-33_cancel_unknown_tones.md)
and the decision records [0002](docs/adrs/0002-phasor-controller.md) and
[0003](docs/adrs/0003-several-unknown-tones.md). Hardware results from before 2026-12-21 are not
valid: the tone generator restarted the phase at every audio block.

### At the ears

Holding the phone at each ear once, then cancelling with the MacBook's own microphone and both
speakers, is a guided, recorded run. On hardware it has been tried with one easy noise only: an 800 Hz tone
the Mac played itself [dropped 12.8 dB at the left ear and 16.7 dB at the
right](docs/experiments/2026-12-24_20-05_first_cancelling_run.md), one run, head still. A noise in the room,
and following a moving head, have not been tried. Read the [notice](docs/first-test.md) before playing it
through real speakers. The figures below are simulated.

| In the made-up room | Reduction at the ears |
| --- | --- |
| 200 Hz tone, head still | [about 15 dB](docs/experiments/2026-12-23_05-30_simulated_calibration.md) |
| 100 Hz hum with harmonics, head still | [about 12 dB](docs/experiments/2026-12-23_05-30_simulated_calibration.md) |
| 200 to 300 Hz, head moved 5 cm, aim left as it was | [10 to 12 dB](docs/experiments/2026-12-23_08-20_reaiming_in_the_guided_run.md) |
| The same, re-aimed from the camera after measuring 5 positions | [14 to 16 dB](docs/experiments/2026-12-23_08-20_reaiming_in_the_guided_run.md) |

Expect less on a desk. [Real audio hardware does things the made-up room leaves
out](docs/experiments/2026-12-23_09-00_hardware_effects_audit.md), such as speakers that compress,
lost audio and settings that change, and the sizes of those effects are guesses. It also needs a
steady noise from one source that stays put. What to measure first is listed in
[the first test](docs/first-test.md#what-the-first-session-should-find-out).

## Try it on the rig

No separate speaker? Start with the [quiet-room test](docs/quiet-test.md), or see
[which script to run](docs/runbook.md#which-script-to-run). The rest of this section plays the noise on one.

With the phone connected over USB:

```bash
python scripts/prepare_phone_testbed.py
```

```bash
python scripts/make_hum_wav.py hum.wav
```

```bash
python scripts/run_quiet.py --source-wav hum.wav --source-peak 0.07 --max-tones 8 --hold-sec 60
```

There are two modes. The default, `--mode probe`, plays a test tone for each new noise tone.
`--mode reuse` measures the speaker path once at the start (about 35 s of quiet tones) and then
cancels new tones from that. It locks about a second sooner and needs no loud test tone, but only
while the phone and speakers stay where they are.

```bash
python scripts/run_quiet.py --mode reuse --source-wav hum.wav --source-peak 0.07 --max-tones 8 --hold-sec 60
```

There is also a small window over the same thing, to pick speakers and mode and watch each
tone's level (run the setup above first):

```bash
python scripts/run_gui.py
```

Leave out `--source-wav` to work on whatever noise is in the room. It stays silent if no tone is
steady enough. Use `--watch-sec` to keep running and pick up tones that appear later.

## Quick start (no hardware needed)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m noise_cancelling.simulate       # try the control loop without hardware
python -m noise_cancelling.simulate_ears  # what the ears would hear, about 40 s
python -m noise_cancelling.simulate_estimates  # ways to aim at the ears, about 45 s
python -m noise_cancelling.simulate_calibration  # calibrate at each ear, then cancel, about 2 min
python -m pytest
```

On Linux, install PortAudio and Tk first (`apt install libportaudio2 python3-tk`).

## Where it goes next

The milestones, with proposed pass marks, are in the [roadmap](docs/roadmap.md).

- [Cancel at both ears](docs/paths/both-ears.md): what one speaker can do, what two can do, and
  how to aim at the ears. In simulation, holding the phone at each ear once is what works.
- [Follow the ears by video](docs/paths/ear-tracking.md): how exact it must be, and how far it has
  come.
- [The native Mac app](docs/paths/mac-app.md): the plan, not built yet.

## Explore the architecture

The [LikeC4 model](architecture/likec4/anc.c4) maps active code and experiments. Archived implementations are excluded.
The [algorithm guide](architecture/likec4/algorithms.md) explains the signal processing and its limits.

Install Node.js 22.24 or newer, then run these commands from the repository root.

```bash
cd noise-cancelling-app/architecture/likec4
npm ci
npm run validate
npm run dev
```

Open the local URL printed by LikeC4. Start at **System overview**.
Select the app and then a subsystem to explore its stages. Use the view menu to open **One tonal feedback cycle**.
Select elements and relationships to inspect descriptions and data flows.
Press Ctrl+C in the terminal to stop the server.

## The code

New here? Read [how a tone gets cancelled](docs/architecture.md), then
[`noise_cancelling/session.py`](noise_cancelling/session.py).

| Path | Contents |
| --- | --- |
| `noise_cancelling/` | the canceller, one folder per step |
| `scripts/` | the commands you run |
| `mobile/phone-noise-source/` | React Native phone app (microphone and test tones) |
| `protocol/` | JSON schemas for commands and run artifacts |
| `docs/` | architecture, runbook, paths ahead, decision records, experiment notes |
| `archive/` | earlier work, kept as a record and not maintained |

Setup and troubleshooting on hardware are in the [runbook](docs/runbook.md).

Readability is checked in CI: no function above a cognitive complexity of 15, and no source
file over 500 lines. Run `tools/lint.sh`.
