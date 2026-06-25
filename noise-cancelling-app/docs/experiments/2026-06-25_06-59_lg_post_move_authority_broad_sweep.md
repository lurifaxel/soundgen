# Experiment: LG post-move authority broad sweep

## Status
- `failed`
- Start time: 2026-06-25 06:59 UTC
- End time: 2026-06-25 07:06 UTC

Approximate time spent on different stages in the experiment:

- deterministic prep: 1 min
- bounded sweep: 7 min

## Purpose
Check whether the moved LG/JBL/Mac setup has any usable authority condition near the current low-frequency range.

## Hypothesis
If the moved geometry is still workable, then a bounded sweep over nearby frequencies and louder source amplitudes will expose one phone-visible source condition.

## Control
Keep the LG phone, `JBL Flip 5`, `MacBook Pro Speakers`, and deterministic prep flow fixed.

## Variable
Sweep `120`, `140`, `160`, and `180 Hz` at source amplitudes `0.12` and `0.18`.

## Primary Metric
`source_over_ambient_db`

## Stop Condition
Stop after the bounded sweep, or earlier if one candidate passes all gate checks.

## Setup
- Device(s): LG H870, `JBL Flip 5`, `MacBook Pro Speakers`
- Signal type: low-frequency tone authority gate
- Control path: `scripts/run_phone_authority_gate_loop.py`
- Important parameters: `--frequencies-hz 120,140,160,180`, `--source-amplitudes 0.12,0.18`
- Source settings: `JBL Flip 5`, source amplitudes `0.12` and `0.18`
- Anti-noise settings: `MacBook Pro Speakers`, anti started at `0.018`, calibrated near `0.0359`
- Commit hash: `00246dd`
- Hardware check: deterministic prep passed and the LG phone stayed connected

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_authority_gate_loop.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --frequencies-hz 120,140,160,180 --source-amplitudes 0.12,0.18`

## Procedure
1. Rerun deterministic prep.
2. Sweep the nearby frequencies at `0.12`.
3. Repeat the sweep at `0.18`.
4. Stop when the failure shape is clear enough.

## Expected Failure Mode
The moved placement keeps the source invisible at the phone, so louder sweeps still fail the source gate.

## Artifacts
- `runs/phone_authority_gate_loop/prep/20260625-065925_phone_testbed_setup/setup_report.json`
- `runs/phone_authority_gate_loop/20260625-0706_post_move_failure_report/report.json`
- `runs/phone_authority_gate_loop/20260625-065936_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070024_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070112_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070200_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070249_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070337_phone_health_diagnostic/report.json`
- `runs/phone_authority_gate_loop/20260625-070425_phone_health_diagnostic/report.json`

## Results
- `120`, `140`, `160`, and `180 Hz` at `0.12` all failed.
- `120` and `140 Hz` at `0.18` also failed.
- Every completed candidate had `0.0 dB` source-over-ambient tone delta.
- The `160 Hz @ 0.18` branch lit the anti path only.
- That branch still had `0.0 dB` source-over-ambient and `38.92959435038377 dB` repeat variation.

## Decision
- `discard`

## Conclusion
The current moved geometry does not provide a phone-visible source condition in the tested band.
The system can now explain the failure clearly for this setup.

## Next Step
Change the physical placement before spending more time on algorithm work.

## Notes
- The sweep was stopped during `180 Hz @ 0.18` after the failure shape was already clear.
- The anti-only anomaly at `160 Hz @ 0.18` does not rescue the setup.
