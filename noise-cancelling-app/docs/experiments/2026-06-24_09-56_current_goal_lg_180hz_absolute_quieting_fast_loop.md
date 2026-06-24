# Current Goal: LG 180 Hz absolute quieting fast loop

## Objective
Find a repeatable `180 Hz` LG `default` controller that produces real source-only quieting by running many cheap offline loops and promoting only strong candidates to hardware.

## Metric
Primary metric: final-hold reduction versus source-only at `180 Hz`.

Canonical comparison is only a guardrail. A candidate that beats canonical but stays negative versus source-only is a failure.

## Boundary
Use LG H870 `default`, JBL Flip 5 source, MacBook Pro Speakers anti output, and the existing phone/Mac harness.

Do not work on PCM source ranking, Pixel comparison, GUI polish, or new hardware paths.

## Iteration loop
1. Replay or simulate a candidate family against existing artifacts.
2. Reject candidates unless they show source-only improvement and stable telemetry offline.
3. Run a one-round hardware smoke for the best candidate.
4. Promote to a five-round benchmark only if the one-round smoke is positive versus source-only.
5. Feed every hardware result back into the next offline screen.

## Success criteria
- Five-round hardware mean source-only final-hold reduction is at least `3.0 dB`.
- At least `4 / 5` rounds are positive versus source-only.
- No round is worse than source-only by more than `1.0 dB`.
- Candidate is not worse than canonical on mean final-hold reduction.
- The winning settings and artifacts are documented.

## Abort criteria
- Three consecutive offline screens produce no source-only-positive candidate.
- Three promoted one-round hardware smokes fail versus source-only.
- Hardware prep fails twice.
- Replay evidence depends on stale or mismatched telemetry.

## Validation path
Use offline replay first, one-round hardware second, five-round hardware only for promoted candidates.

Prefer one-shot commands and saved summaries so the next iteration can start without manual interpretation.
