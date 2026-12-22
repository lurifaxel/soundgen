# Archive

Earlier work on this proof of concept, kept as a record. **Nothing here is maintained,
tested, linted or expected to run**, and live code must not import from it.

To run any of it, check out a commit from before the move (for example `402eb3e`).

| Period | What it was | Where |
| --- | --- | --- |
| May 2026 | Mac-only adaptive (LMS) noise canceller, its GUI and simulations | `src/noise_canceller.py`, `src/anc_gui.py`, `src/anc_*` |
| June 2026 | Phone in the loop: quiet-spot searches, 140 and 180 Hz predictive controllers, replay gates and benchmarks | `scripts/`, `benchmarks/`, `runs/` |
| December 2026 | First verified cancellation of one known tone, replaced by the current canceller | `scripts/run_phone_solve.py`, `scripts/verify_phone_solve.py` |
| All of the above | Experiment notes, runbook and theory write-ups | `docs/` |

Hardware results from before 2026-12-21 are not valid: the tone generator restarted the
phase at every audio block.
