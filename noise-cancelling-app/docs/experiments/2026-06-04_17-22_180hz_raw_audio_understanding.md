# Current Understanding: 180 Hz raw-audio predictive ANC

## Snapshot
- Status: `active`
- Last updated: `2026-06-04 17:22 UTC`
- Scope: what the JBL Flip 5 / MacBook Pro Speakers / Android phone experiment program has established about the 180 Hz quiet-spot and predictive-hold path

## What We Know
- The harness can now run a bounded 180 Hz hardware validation end to end and the raw-audio score comes from the actual uploaded WAV in the phone server run directory, not from the experiment directory or heartbeat metadata.
- The raw-audio lookup bug mattered: using the wrong run root made the report look inconsistent even though the phone had uploaded audio successfully.
- The current JBL/Mac/phone geometry can produce a real 180 Hz quiet-spot, but the repeatable result is still weak: the trimmed sweep reached about `5.08 dB`, below the original `6 dB` pass threshold.
- The same geometry can also fail badly on longer predictive holds: the verified 6-second raw-audio hardware run produced `reduction_db = -32.9035 dB`, meaning the predictive hold worsened the tone metric relative to control.
- The new raw-audio path is useful because it can distinguish control from candidate on real recorded WAVs; the previous heartbeat-only summaries were too coarse and could collapse distinct windows into identical telemetry.
- A centered short raw-audio window is the right default for replay and scoring. On the 180 Hz hold, a 200 ms window from the middle of the capture produced stable tone phase and magnitude values from the real WAVs.
- The 180 Hz final-hold report can now be replayed directly from `final_score.local_control_score.raw_capture` and `final_score.raw_capture`, which means replay is not limited to sweep-style reports.
- The phone raw-audio upload state is tracked under `mic_meter.raw_audio_capture` in the heartbeat, but the uploaded file location comes from `/api/state`.
- The Mac system output volume and generated source amplitude are part of the experiment, not incidental details. On this geometry, `0.06` source amplitude is the better quiet default, while `0.04` was too low for reliable visibility and `0.12` was needed for one health diagnostic to pass.
- There is no phone-side media-volume control in the current measurement-only quiet-spot path. Any future "phone volume" discussion should be about the older phone-tone/reference setups, not the current JBL/Mac/phone measurement flow.

## What Seems Non-Viable
- Treating the heartbeat summary as the source of truth for raw-audio artifacts is not viable.
- Broad loud sweeps are not a good default for this setup. They are expensive, hard to interpret, and not necessary once the bounded raw-audio path exists.
- The current predictive hold logic is not yet stable enough to treat as product-like ANC. It updates, but it does not yet turn updates into a sustained raw-audio improvement on real hardware.
- The short-window extractor does not rescue the current 180 Hz hold. Sweeping raw windows from `50 ms` to `1 s` still left the candidate worse than control on tone reduction, so the failure is not just the window length.
- A fixed `140 Hz` path is less promising than `180 Hz` in the current JBL/Mac/phone geometry.
- A one-shot sweep candidate should not be trusted without a retest; the `140 Hz` work produced at least one false positive that collapsed on confirmation.

## What Still Looks Plausible
- The raw-audio scoring path is now the right foundation for controller work.
- The `180 Hz` path is still the best current candidate for further algorithm work because it is the strongest repeatable quiet-spot result we have in this geometry.
- A tighter predictive controller may still improve the measured metric, but it needs a better error signal and likely shorter-window feedback.
- The current controller shape likely cannot converge just by changing the raw window length. A different update rule, likely closer to a complex tone-error controller, is the more plausible next step.
- Replay using recorded real WAVs remains useful for debugging control-law behavior before another loud hardware run.
- A short, bounded hardware validation can still be valuable after controller changes, as long as it stays focused on control vs candidate and not on broad search.

## Current Constraint
- The current physical geometry and controller combination are close enough to show cancellation, but not stable enough to sustain a large positive hold without better feedback and tighter control logic.

## Algorithm Overview
- The current experiment loop uses a bounded phone/Mac prep flow, a short health diagnostic, raw-audio capture for the control/candidate hold windows, and predictive updates during the final hold.
- Scoring now prefers the raw WAV when available, with telemetry as fallback.
- Replay scripts can re-score recorded runs offline to expose whether the controller saw real differences or was effectively blind.

## Domain Terms
- `JBL Flip 5`: the external speaker used as the source tone device.
- `MacBook Pro Speakers`: the laptop speakers used as the anti-noise output device.
- `phone`: the Android device acting as the measurement mic.
- `raw-audio scoring`: measuring the uploaded WAV directly instead of relying only on heartbeat telemetry.
- `control`: the source-only reference window.
- `candidate`: the anti-noise setting being tested.
- `reduction_db`: the measured decrease in the target band versus control; negative values mean the candidate got worse.
- `health diagnostic`: the short bounded setup check that confirms the source and anti paths are visible before the main run.

## Most Useful Next Experiments
- Run a controller-tightening experiment that uses the raw-audio metric directly and checks whether the predictive hold can move the 180 Hz score in replay before another hardware run.
- Try shorter-window raw-audio scoring for the hold phase so the controller sees changes sooner.
- If needed, do one more bounded hardware validation after the controller changes, but keep it narrow and compare only control versus candidate.

## What To Change
- Keep using `/api/state` for artifact roots.
- Keep raw-capture bounded to the control and candidate windows, not the whole sweep.
- Tighten the predictive update rule so it works against a shorter, more sensitive error signal.
- Preserve deterministic prep and the short health diagnostic; do not go back to ad hoc manual setup.

## What Not To Spend Time On
- Another broad loud sweep.
- More work on `140 Hz` as the primary path unless there is a new reason to revisit it.
- Heartbeat-only scoring for the final hold.
- Treating a single candidate win as durable without confirmation.

## Evidence Links
- [2026-06-04_16-54_180hz_raw_audio_hardware_validation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-04_16-54_180hz_raw_audio_hardware_validation.md)
- [2026-06-04_16-42_raw_audio_predictive_scoring.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-04_16-42_raw_audio_predictive_scoring.md)
- [2026-06-04_16-31_180hz_predictive_replay_diagnosis.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-04_16-31_180hz_predictive_replay_diagnosis.md)
- [lessons.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/lessons.md)

## Notes
- This snapshot intentionally focuses on the recent 180 Hz raw-audio work and the harness changes that made it trustworthy.
- It is a living summary, not a final verdict on the controller.
