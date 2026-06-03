# Current Understanding: source variance robustness on the live 140 Hz quiet spot

## Snapshot
- Status: `active`
- Last updated: `2026-06-03 09:35 UTC`
- Scope: the live `140 Hz` quiet-spot SPSA path under three source-variance cases on the current JBL / Mac / Android setup

## What We Know
- The base live `140 Hz` quiet-spot path is real and still the strongest live branch we have.
- Mild source variance is now the main robustness gap, not whether the quiet spot exists at all.
- On the current setup, all three scoped source-variance tests were run and recorded:
  - frequency drift only: the controller still found a strong short-lived candidate, but the final `6 s` hold failed the `6 dB` gate with `-0.539 dB` tone reduction.
  - amplitude modulation only: the controller again found a strong short-lived candidate, but the final `6 s` hold failed the gate with `-0.638 dB` tone reduction.
  - frequency drift plus amplitude modulation: the controller produced the most interesting robustness result, but it still failed the gate with only `1.624 dB` tone reduction over the final `6 s`.
- The combined-variance run did not collapse completely, which is useful: it shows the controller can still produce a positive quiet-spot effect even when the source moves in two ways at once.
- The short-lived search behavior stayed healthy in all three cases. The failure is in long-hold robustness, not initial candidate discovery.
- The source-variance experiments were run with the same general live path:
  - `140 Hz` base tone
  - calibration-seeded SPSA
  - interleaved source-only control
  - phase-frozen final hold segments

## What Seems Non-Viable
- Assuming the live `140 Hz` proof automatically extends to source drift without retuning the hold logic.
- Treating the frequency-drift or amplitude-modulation tests as separate algorithm failures. The controller still found good local candidates; the problem is robustness under variance.
- Expecting the current hold strategy to satisfy the `6 dB for 6 s` gate under source variance just by re-running the same search.

## What Still Looks Plausible
- The current `140 Hz` path as a base for future robustness work.
- A hold strategy that explicitly tracks or re-locks under source movement instead of freezing to one candidate.
- A source-variance-aware experiment ladder that tests drift and modulation separately before combining them.
- A more general robustness study if we want to know how much variance the current geometry can actually tolerate before a new placement or hardware change becomes necessary.

## Current Constraint
- The live path can produce a good quiet spot, but it is not yet robust to mild source variance for a full `6 s` hold.
- The current failure mode is not a dead hardware chain; it is hold stability under moving-source conditions.

## Algorithm Overview
- The controller starts from a calibration-seeded `140 Hz` anti-tone.
- SPSA perturbs amplitude and phase to improve the phone-side score.
- The final hold uses interleaved source-only control and frozen-phase 1-second segments.
- For the variance tests, the JBL source itself was modulated in frequency, amplitude, or both while the rest of the setup stayed fixed.

## Domain Terms
- `dBFS`: digital level relative to full scale; negative values are normal.
- `quiet spot`: the phone-mic position where the anti-tone should cancel the source most strongly.
- `SPSA`: a small-step search that perturbs amplitude and phase and keeps the direction that improves the score.
- `interleaved control`: alternating the candidate hold with a matching source-only window so the improvement is measured against nearby baseline conditions.
- `frozen phase`: keeping the anti-tone phase fixed during the final hold instead of continuously re-locking it.
- `source variance`: controlled changes in the source tone over time, here either frequency drift, amplitude modulation, or both.

## Most Useful Next Experiments
1. Test whether a small hold strategy change can recover the `6 dB for 6 s` gate under source variance.
2. If that does not help, compare against a source-variance-aware controller that explicitly re-locks during the hold.
3. If the next question is physics rather than control logic, measure how much source variance the current geometry can tolerate before the quiet spot disappears.

## What To Change
- Keep the `140 Hz` base path, but make the hold logic more variance-aware.
- Preserve interleaved source-only control for any future robustness proof.
- Consider separate experiment branches for frequency drift and amplitude modulation before combining them.

## What Not To Spend Time On
- Realtime `nlms`, `rls`, or `ap` as a substitute for the quiet-spot path on this setup.
- Replaying old quiet-spot winners without rechecking source conditions.
- Treating the three variance failures as if they were equivalent to the earlier algorithm-comparison failures; they are a different question.

## Evidence Links
- [Frequency-drift-only experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_08-58_source_frequency_drift_hold.md)
- [Amplitude-modulation-only experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_09-02_source_amplitude_modulation_hold.md)
- [Combined variance experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_09-06_source_frequency_and_amplitude_variance_hold.md)
- [Goal snapshot](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_09-12_current_goal.md)

## Notes
- The combined variance case was the most informative one because it still produced a positive 6-second tone reduction, even though it fell far short of the `6 dB` target.
- The evidence suggests the next useful question is how to make the hold more robust, not whether the quiet spot exists in the first place.
