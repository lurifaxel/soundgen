# Agent Instructions

The goal is at the top of [README.md](README.md#goal). Read it first, and change it only there.

Use `docs/runbook.md` as the source of truth for milestones, prerequisites, and run commands.

## Currently working on

**Hardware in use by:** Luna: both Macs and iPhone, fresh Wi-Fi calibration plus bounded drifting-tone A/B, since 19:56 until 20:15 UTC

**No hardware experiments** until axel says the setup is back (axel, 2026-12-30 12:12 UTC: the hardware is out and about).

Agents at work (one line each: who, what):

- Claude (fridge and fan thread): tuning continuous following for wandering hums, simulation only, no hardware.
- Claude (real-tests thread): one list of what needs physical checks and the launcher for that sitting, software only.
- Built-in hardware thread: ear mode on all recorded hums toward noise_cancelling/limit.py; the Quiet window; simulation only

Add your line when you start and remove it when you are done, so that more agents can work at once. Change
only your own line, and get each change onto main right away. On a merge conflict, keep the other lines.

Only one agent may use the hardware (the Macs and the phone) at a time. To claim it, pull the latest main,
check that the hardware line says nobody, and replace that with who you are, which Macs and phone, what for,
since when and until about when (UTC). Get that claim onto main, on its own, before the first sound. If the
push or merge is refused, pull and check again. Set the line back to nobody when you are done. If a claim is
well past its end time, its agent may have stopped: check with the coordinator before taking over.

## Operating Rules

- Prefer deterministic, repeatable, one-shot workflows.
- Keep experiment setup, inputs, outputs, and calibration explicit.
- Reduce runtime, supervision, and token cost when possible.
- Improve noisy manual procedures instead of working around them.
- Before merging a code change, run the test files that touch it, such as
  `python -m pytest tests/test_window.py`, and `tools/lint.sh`. The full `python -m pytest` takes minutes:
  run it only for a change that many tests depend on, and never while someone is waiting for that change.
- Before merging a change to a live mode (`scripts/live_cancel.py`, the ear mode, the camera or the phone
  server), also run the rehearsal, about a minute: `python -m pytest tests/rehearsal.py -n 4`.
- Write outline first: a file opens with what it does and its main function; details follow.
- Put code in the folder of the step it serves; see `docs/architecture.md`.
- Nothing may import from `archive/`.
- Create an ADR in `docs/adrs/` for larger design changes.
- Commit and push implementation, experiment, and documentation changes.

## Speed

Optimise for progress in calendar time, and keep looking for ways to move the project faster. Nothing is in
production, so an occasional error matters less than waiting: ship the smallest version that unblocks the next
run, run only the tests that touch a change, and merge without waiting. The volume limit and the runaway stop
are not part of this trade: they protect the listener's ears.

Minimize calendar waiting time by default, without being asked:

- Split work that can run side by side right away. Never queue independent tasks behind each other.
- Use the shortest test that can answer the question, and go longer only if the result is unclear.
- While waiting for a person, a device or a test, do the next useful silent work.
- Merge small changes as soon as they work. Rehearse changes to sound or flow in simulation before axel tries
  them. Trivial changes, such as graphics and text, go straight to axel, who will just look.
- Prepare everything before asking axel for a real test, so it can start at once.
- After each round, name the biggest remaining delay and remove it.

Calendar time optimization means reducing the human-in-the-loop time to a minimum:

- Find faults without axel wherever possible. First in simulation, then on the real Macs without axel: play the
  noise from one Mac, run the app on the other, and check from the log and microphone that it starts and does
  what it should.
- Ask for axel's ears or hands only for what nothing else can answer, and only once the app has passed those
  checks.
- When axel is needed, make each minute count: have everything ready, and get as many answers as possible from
  one sitting.

## Before Runs

Before starting the GUI, phone app, or experiments, verify prerequisites from `docs/runbook.md`.

For phone/Mac runs, use:

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

If prerequisites cannot be confirmed, stop and ask.

While someone is running an experiment on the Mac, start no tests, uploads or other heavy work there: it can
stall the sound and spoil the run.

## Experiment Notes

Before starting or changing an experiment, create or update a note in `docs/experiments/`.

Use this filename format:

```text
YYYY-MM-DD_HH-MM_<readable-slug>.md
```

Use UTC for the timestamp.

Every experiment gets a note, simulated or on real hardware: also one the person starts themselves, a quick check, a
diagnostic or a throwaway measurement. If the note was not written beforehand, write it from the saved
results as part of reading them, and say in it that it was written afterwards. Report a run's results
only together with its note.

Follow `.codex/skills/experiment-runner/SKILL.md` for what goes in the note, when to add to
`docs/experiments/lessons.md` and when a new current-understanding summary is due.

Read the related earlier notes first. The rest of the documentation: what is being worked toward is in
`docs/roadmap.md`, durable findings in `docs/experiments/lessons.md`, design decisions in `docs/adrs/`.

Every run of `first_run.py`, finished or not, leaves `summary.txt` in its session folder: read that first.

When the active goal changes, completes, aborts, or becomes impossible, update a dated goal snapshot.

## Recordings

`runs/` is not in git. It is backed up to the private Hugging Face dataset `lurifaxel/soundgen-recordings`,
which also holds the index (`index/runs.csv`: date, room, noise source, settings, experiment note and checksum
per run). Never make that dataset public or copy recordings or the index into this public repo.

- To find a recording: `uv run tools/backup_recordings.py list 800`, then `... fetch <run>` to download only it.
- After a run on the Mac, back it up: `uv run tools/backup_recordings.py backup`.
- Both need a Hugging Face login, or `HF_TOKEN` with read access to the dataset.

## Git Workflow

- Check `git status --short` before staging.
- Stage only files changed for the current task.
- Leave unrelated user changes untouched.
- Commit with a concise message that names the intent.
- Push the current branch after the commit succeeds.
