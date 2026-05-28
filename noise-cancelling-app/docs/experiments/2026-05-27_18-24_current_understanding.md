# Current Understanding: 140 Hz proof, broader scope open

## Snapshot
- Status: `done`
- Last updated: `2026-05-27 18:24 UTC`
- Scope: What the experiment program now says about the JBL Flip 5, MacBook speaker, Android phone, and current placement after the `140 Hz` proof run.

## What We Know
- The `140 Hz` quiet-spot target is proven on the current setup.
- The adaptive harness can find a candidate, confirm it over repeated windows, and hold it for `10 s`.
- The winning `140 Hz` candidate was amplitude `0.105`, phase `22.5 deg`.
- The final 10-second hold measured `7.43 dB` reduction versus the local source-only control.
- The phone mic feedback path is usable and the phone low-frequency estimate can lock onto `140 Hz` with high confidence when the source is healthy.

## What Seems Non-Viable
- `80 Hz` on the same geometry is still not viable from the earlier authority and visibility work.
- The earlier broader `80/140/200 Hz` target is not proven as a whole, because only `140 Hz` has been completed successfully.

## What Still Looks Plausible
- Repeating the exact `140 Hz` setup should be feasible for repeatability confidence.
- `200 Hz` is still plausible in principle because the authority check looked favorable there, but it has not been proven.
- Placement changes could still make `80 Hz` viable, but that is a separate setup question.

## Current Constraint
- The narrow `140 Hz` objective is no longer blocked.
- The remaining unknown is whether the `140 Hz` result repeats cleanly and whether any broader multi-tone target is worth resuming.

## Algorithm Overview
- The current 140 Hz result came from an adaptive quiet-spot search.
- The runner started the JBL source at `140 Hz`, used the phone mic heartbeat to estimate the source band after warmup, scored candidate MacBook anti-tones against a nearby source-only control, then repeated the top candidates before a 10-second final hold.
- The winning candidate was selected from the repeated confirmation windows, not from a single short probe.
- The harness kept local controls and the final hold separate so short-lived transients would not count as success.

## Domain Terms
- `JBL Flip 5`: the Bluetooth speaker used as the external noise source.
- `MacBook speaker`: the anti-noise speaker that plays the cancelling tone.
- `Android phone mic`: the feedback sensor that measures whether the sound got quieter.
- `dBFS`: a digital level measure from the phone mic pipeline, not calibrated room loudness.
- `Source-only control`: a measurement of the JBL tone without anti-noise so the candidate can be compared against a nearby baseline.
- `Quiet spot`: the anti-tone setting that makes the phone mic read lower than the source-only control.
- `Hold`: the final 10-second validation window that must stay quiet enough to count.
- `Candidate confirmation`: repeating the strongest short-window candidates before trusting them.

## Most Useful Next Experiments
- Rerun the same `140 Hz` setup to check repeatability.
- If repeatable, decide whether the project stays scoped to `140 Hz` or expands back to `200 Hz`.

## What To Change
- Keep the current harness.
- Record JBL source level in future notes whenever source amplitude changes.

## What Not To Spend Time On
- More optimization on `80 Hz` with the current geometry.
- More source-visibility debugging for `140 Hz` unless the signal path regresses.

## Evidence Links
- [140 Hz quiet spot proof](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_16-25_140hz_quiet_spot_proof.md)
- [Phone source authority max volume](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_11-06_phone_source_authority_max_volume.md)
- [JBL source visibility sweep](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-56_jbl_source_visibility_sweep.md)

## Notes
- This snapshot supersedes the earlier broader viability summary for day-to-day decision making.
- The earlier broad summary remains useful historically, but this file is the freshest state of the project.


Big model's thoughts on how we might improve the speed of the adaptation:

The current search is a conservative black-box search: try candidate anti-tones, measure
  phone RMS, compare against a nearby source-only control, refine around winners, confirm,
  then hold for 10 seconds. It worked, but it is slow because it spends a lot of time proving
  candidates are real.

  Options to improve it:

  Successive halving
  Good generic measurement strategy. It helps evaluate candidates efficiently without
  assuming the answer.

  SPSA/random perturbation gradient
  Worth keeping. It can adapt without knowing the exact tone and works with noisy black-box
  measurements.

  Extremum-seeking control
  Very relevant. This is close to “keep adjusting until the measured sound gets quieter.”

  Complex tone-bin feedback
  High-value if we can get it from the phone. It gives better signal than raw RMS and could
  make adaptation much smarter.

  Model the MacBook-to-phone path
  Useful calibration layer, especially for making search less blind. But it may be fragile if
  geometry changes.

  Source-reference mode using the JBL waveform
  Useful for lab proofs, but less aligned with the ideal if the final product does not
  control or know the source. Keep it for controlled demos, not as the main path.

  My recommendation for the ideal path:

  - Main path: extremum-seeking or SPSA
  - Measurement upgrade: complex tone-bin feedback
  - Efficiency layer: successive halving
  - Optional calibration: secondary-path model

  That points toward a controller that can adapt from phone feedback without being told the
  exact incoming tone.

   A good sequence should be:

  1. Repeat 140 Hz Once
     Prove the result is repeatable with the current harness.
     Purpose: make sure the 7.43 dB for 10 s result was not a one-off.
  2. Add Fast Single-Tone Mode
     Use it only as a development tool, not the final algorithm.
     Purpose: shorten iteration time while we build better adaptation.
  3. Add Successive Halving
     Briefly test many candidates, keep only the best few for longer scoring.
     Purpose: make the current search faster without making it less honest.
  4. Add Complex Tone-Bin Feedback
     Have the phone report the measured tone magnitude, and ideally phase, around the
     dominant frequency.
     Purpose: improve the feedback signal so we are not optimizing broad RMS blindly.
  5. Build SPSA Controller
     Use small random perturbations to amplitude/phase and update based on whether the phone
     metric improves.
     Purpose: move from grid search toward real adaptation.
  6. Build Extremum-Seeking Controller
     Continuously dither and steer toward lower phone-measured tone energy.
     Purpose: make the controller track slow drift instead of doing one static search.
  7. Add Secondary-Path Calibration
     Measure how MacBook speaker output reaches the phone mic.
     Purpose: speed up convergence and reduce trial-and-error.
  8. Try 200 Hz
     After the algorithm improves on 140 Hz, test another plausible frequency.
     Purpose: check whether the approach generalizes beyond the exact proof tone.
  9. Revisit 80 Hz Only After Geometry Changes
     Purpose: avoid burning time on a frequency the current geometry already says is weak.

  Practical near-term order:

  1. Repeat 140 Hz
  2. Successive halving
  3. Complex tone-bin feedback
  4. SPSA
  5. Extremum-seeking

  That gets us from “working proof” toward “adaptive controller” without spending much more
  time on demo-only tricks.

  A stronger sequence for getting closer to the ideal outcome is:

  1. Secondary-path calibration
     Figure out how MacBook sound reaches the phone.
  2. Use that calibration for initial anti-tone
     Start from a calculated best guess instead of random/grid search.
  3. SPSA
     Refine amplitude and phase from that initial guess until the phone reading improves.
  4. Extremum-seeking
     Keep making small adjustments to stay near the quietest point as timing/geometry drifts.


But it should not be a crude manual switch. It should probably work per frequency band:

  - 80-250 Hz: actively cancel if the system has authority.
  - Stable bins: use precise phase/amplitude tone control.
  - Wider bands: use adaptive filtering or band-energy optimization.
  - Frequencies where the speaker cannot help: leave alone.
  - If measurements show it is making things louder: immediately reduce or disable that band.

So the ideal architecture is:

  1. Listen / classify
      - What frequencies dominate?
      - Are they stable?
      - Is the noise tonal, broadband, or transient?
      - Does the anti-speaker have enough authority at those frequencies?
  2. Pick controller per band
      - Tone-bin controller for stable tones.
      - Multi-tone controller for fan/hum harmonics.
      - Adaptive filter for broader predictable noise.
      - No-op for noise we cannot safely improve.
  3. Continuously verify
      - Measure whether the quiet spot is actually quieter.
      - Track drift.
      - Back off if it gets worse.
  4. Use calibration
      - Secondary-path calibration tells the system how the anti-speaker reaches the mic/
        listener.
      - That makes the first guess much better and adaptation faster.

  Our current 140 Hz proof is one small slice of that ideal: stable single-frequency low-
  frequency cancellation. The next serious step is to turn that slice from “search until it
  works” into “detect, initialize from calibration, adapt, and stay locked.”