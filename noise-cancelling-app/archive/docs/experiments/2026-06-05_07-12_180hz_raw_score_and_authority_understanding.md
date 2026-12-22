# Current Understanding: 180 Hz raw-score and authority path

## Snapshot
- Status: `active`
- Last updated: `2026-06-05 07:12 UTC`
- Scope: current JBL Flip 5 / MacBook Pro Speakers / phone-mic quiet-spot work around `180 Hz`

## What We Know
- The quiet-source floor of `0.04` is visible on the phone mic at `180 Hz`, so the source can be kept calm without losing the test signal.
- Mac output volume `100` remains the baseline; there is no useful phone-side media-volume knob in this measurement-only flow.
- Raw-audio scoring for the live candidate path is now trustworthy enough to break ties and expose real candidate differences.
- The best live `180 Hz` grid candidate on the raw-scored run was `0.006258 @ 191.173799 deg`, and it repeated cleanly in confirmation.
- The same `0.006258 @ 191.173799 deg` candidate now also repeats cleanly across five confirmation passes, so the candidate itself is repeatable even though the hold still fails.

## What Seems Non-Viable
- Telemetry-only live candidate scoring is too coarse. It can flatten different candidates into the same score and pick a weak tie-break winner.
- Raw-audio scoring alone does not rescue the current controller. Even with the better ranking, the final hold still collapses.
- The best candidate can be repeatable without being stable. Five confirmation passes on the same `180 Hz` candidate were coherent, but the 10-second predictive hold still failed hard.
- A louder source is not the answer by itself; the quiet-source path still exposes the same stability problem.

## What Still Looks Plausible
- Better controller/authority tuning around the raw-scored `180 Hz` candidate.
- Small adjustments to the update rule or hold logic, now that the score signal is more faithful.
- Using the raw-scored candidate as a better seed than the old telemetry-scored one.
- The current seed is now good enough to reuse; the next gain has to come from hold stability, update sizing, or authority balance.

## Current Constraint
- The live controller still loses the quiet spot during the hold, so the remaining problem is controller stability and authority balance, not just ranking.

## Algorithm Overview
- The current flow seeds from a software-derived `180 Hz` candidate, scores live candidates from raw WAV windows, confirms the best candidate, then runs a short predictive hold with complex-step tracking.

## Domain Terms
- `raw-audio scoring`: scoring from the uploaded phone WAV instead of from phone telemetry only.
- `candidate`: a proposed anti-noise amplitude and phase pair for the Mac speaker.
- `confirmation`: a short repeat check of the best live candidate before the hold.
- `hold`: the final short live run where the candidate is expected to stay quiet.
- `authority`: whether the Mac anti-tone is loud or strong enough at the phone mic to matter.

## Most Useful Next Experiments
- Re-check the controller update rule around the raw-scored `180 Hz` candidate.
- Compare a couple of small authority or amplitude-step changes against the same raw-audio baseline.

## What To Change
- Keep raw-audio scoring in the candidate path.
- Keep the quiet `0.04` source floor as the diagnostic baseline.
- Focus next changes on controller stability, update sizing, and candidate authority.
- Focus next changes on controller stability, update sizing, and candidate authority rather than more search breadth.

## What Not To Spend Time On
- Telemetry-only ranking for live candidate selection.
- More source-volume increases as a substitute for controller stability.

## Evidence Links
- [Raw-score candidate validation note](./2026-06-05_07-02_180hz_raw_score_candidate_validation.md)
- [Quiet-source validation note](./2026-06-05_06-49_180hz_quiet_source_validation.md)
- [Quiet-source estimator search note](./2026-06-05_06-53_180hz_quiet_source_estimator_search.md)

## Notes
- The raw-scored live run produced real WAV artifacts for baseline, candidates, confirmations, and final hold.
- The candidate ranking improved, but the hold still failed, so the score signal is better than the old telemetry-only path without being sufficient on its own.
- The latest repeatability gate proved that the candidate is not the limiting factor; the hold logic is.
