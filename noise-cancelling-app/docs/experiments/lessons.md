# Experiment Learnings

This is the short, reusable memory for experiment work. Keep it to durable findings, not per-run notes.
Some items below are from older LG_H870 phone-tone or phone-reference experiments, not the JBL Flip 5 quiet-spot setup. Keep setup context attached to each bullet.

## Current Learnings

- The experiment note for each run stays in `docs/experiments/YYYY-MM-DD_HH-MM_<slug>.md`.
- The skill should stay generic; specific findings belong here or in the relevant experiment note.
- A one-shot experiment wrapper is only reliable if it knows the experiment output root it should inspect afterward. If it guesses the wrong root, it can read a stale report from another family and make the run look inconsistent.
- Raw-audio artifacts should be resolved from the phone server's `/api/state` run directory, not from the heartbeat. The heartbeat is good for readiness, but it does not carry the artifact root needed to find uploaded WAVs.
- The raw-audio hardware rerun proved the artifact path matters: once the report pointed at the actual uploaded WAV, the result became trustworthy enough to use for controller diagnosis.
- A centered short raw-audio window around the middle of the capture is a better default than the full capture for replay and scoring. On the 180 Hz hold, the 200 ms centered window gave stable tone phase and magnitude estimates from the real WAVs.
- The short-window extractor works, but it does not rescue the current 180 Hz hold: sweeping raw windows from 50 ms to 1 s still left candidate worse than control on tone reduction. The failure is the control law, not just the window length.
- The 180 Hz final-hold report can be replayed directly from `final_score.local_control_score.raw_capture` and `final_score.raw_capture`; it is not limited to sweep-style frequency reports.
- In the current JBL/Mac/phone geometry, `180 Hz` is the strongest repeatable quiet-spot candidate we have, but the best short result is still only about `5.08 dB`, below the original `6 dB` pass threshold.
- The verified 6-second predictive `180 Hz` hold worsened the raw-audio metric by a large margin. That means the remaining problem is controller quality and feedback sensitivity, not just the harness.
- Heartbeat summaries are too coarse for predictive hold scoring in this geometry. The controller needs a shorter-window, raw-audio-derived error signal if it is going to see the difference between control and candidate windows.
- A Metro restart is not enough to prove the phone app is live. The harness should require a fresh phone heartbeat after reload, otherwise stale status can make a dead or disconnected app look healthy.
- The phone raw-audio upload state lives under `mic_meter.raw_audio_capture` in the heartbeat, not at the top level. Any upload diagnostic that looks at the wrong path will falsely report failure even when the phone has already uploaded the WAV and metadata.
- For the dense null sweep, raw audio should stay limited to the baseline, authority, and best-retest windows; the candidate grid should use telemetry so the sweep stays bounded and upload validation stays separate.
- In the current JBL/Mac/phone geometry, `180 Hz` is a better candidate than `140 Hz`, but the best repeatable result in the trimmed sweep was still only about `5.08 dB`, so the setup is close but not yet at the `6 dB` pass threshold.
- A single-sweep false positive can happen on `140 Hz`: one sweep candidate looked excellent, but the best retest collapsed badly. Treat one-shot candidate wins as untrusted until the retest confirms them.
- The quiet one-shot wrapper is a good default workflow because the final structured artifacts are enough to write the note afterward. The live transcript does not need to stay verbose as long as the wrapper saves `setup_report.json`, the experiment `report.json`, and a final summary file.
- The paired `140 Hz` learning trial is the better default algorithm-learning harness than separate frozen and predictive runs. One prep, one health diagnostic, one fixed source baseline, and one shared authority seed make the comparison cleaner, and the offline replay step gives a cheap way to inspect tracker decisions after the live run.
- The LG_H870 can produce a clearly audible `1000 Hz` tone when the app is in the right state and the run starts cleanly.
- The same phone does not reliably produce an ear-audible `120 Hz` tone in the same setup, even when the run completes and the mic sees a signal.
- A back-to-back `1000 Hz` run can collapse in mic strength compared with the first clean-start run.
- The collapse was caused by the app stopping its polling after a `stop` command; removing that latch lets later runs reconnect and play normally without restarting the app.
- UI/state matters: if the app is on the wrong screen or stale launcher state, the run can be misleading.
- Android dev-client launch on the LG_H870 works when adb starts the Expo URL without intent categories; adding `DEFAULT` / `BROWSABLE` categories can trip an Expo dev-launcher `NullPointerException`.
- The GUI should treat `adb reverse`, Metro readiness, phone server health, foreground `MainActivity`, and phone heartbeat as one startup contract; any missing piece can look like an audio failure.
- Mic metrics are useful for confirming the pipeline, but they do not directly equal human loudness.
- Python modules used by both scripts and package-style imports need dual-mode imports or a repo-root `sys.path` setup; direct commands such as `python src/noise_canceller.py --gui` do not automatically make `src.*` package imports available.
- Android phone mic dBFS is relative to the phone audio pipeline, not room SPL. Use deltas, not absolute values, as the experiment metric.
- If the shell does not have `adb` on `PATH`, use the Android SDK binary path directly for recovery work; device access can still be healthy even when the shell path is not.
- The phone telemetry path can expose richer low-frequency fields (`low_frequency_telemetry`, band levels, clipping, stability), but the Mac will only see them after the phone server is restarted on the updated code; a stale server can reject new command kinds and hide the new fields entirely.
- After restarting the phone server, the mic meter may need a fresh enable command before the heartbeat resumes streaming live samples; an initial `unknown`/stale state does not always mean the phone is broken.
- Telemetry-guided quiet-spot ranking is better than RMS-only ranking, but in the current JBL/MacBook/LG_H870 geometry it still only reached about `0.6 dB` reduction for a `140 Hz` 10-second hold, so search tuning alone is not enough yet.
- Moving the JBL source out to about 5 m made the source weaker at the phone, but it still did not make the Mac anti-noise path competitive enough. On the 2026-06-03 authority sweep, `80 Hz`, `140 Hz`, and `200 Hz` all failed the `6 dB` anti-vs-source threshold.
- When scripts live under `scripts/` and import `src.*`, they need a repo-root `sys.path` bootstrap for direct invocation from the repo root; otherwise the experiment command fails before the run starts.
- Quiet-spot replay candidates are geometry-specific: if the Mac, JBL Flip 5, or phone move, a previously good `140 Hz / amp / phase` tuple can stop working or become worse than control. Treat replay as a convenience only when the setup has not moved.
- Assuming a farther source automatically makes the quiet-spot geometry viable. It can lower the source level, but it does not guarantee enough anti-noise authority at the phone mic.
- In the current JBL/MacBook/LG_H870 placement, a fixed `140 Hz` search can complete without finding any reduction over source-only control; treat that as a calibration/geometry problem, not just a stale-candidate problem.
- A secondary-path-derived seed can help the quiet-spot search explore the right neighborhood, but in this geometry it still did not survive confirmation or the 10-second hold. Use the seed as search guidance, not as evidence that the current setup can hit the `6 dB for 10 s` goal by itself.
- A calibration seed can improve the short-lived `140 Hz` RMS search surface even when it does not improve the tone metric or the final hold. In the current geometry, the seeded search found a stronger RMS candidate and a stronger final-hold RMS than the unseeded search, but neither run produced a clearly positive tone-reduction hold. Treat the seed as a search aid, not as proof of a predictive controller.
- A fresh authority-derived `140 Hz` seed is a better geometry snapshot than the older IR artifact, but it still did not beat the unseeded search on the tone metric or the final hold. In the current geometry, fresh calibration is useful for seeding search, not yet for proving a predictive anti-tone.
- When the authority report is taken at the same source amplitude as the search, the derived `140 Hz` seed can beat the uncalibrated start on the short tone metric, but it still does not hold by itself. Use the live authority report as an initialization step, not as a full solution.
- A short-horizon predictive `140 Hz` tracker seeded from the fresh authority report can beat the frozen-hold baseline on the tone metric under mild phase drift, but only narrowly (`0.0269 dB` vs `-0.2845 dB` final tone reduction). Treat this as a proof that prediction can help, not as evidence that the current predictor is strong enough for product-grade ANC.
- A continuous predictive tracker must stay seeded with a real anti-tone; if the search side collapses to amplitude zero, the tracker effectively has nothing to follow. The first continuous pass showed that the amplitude correction rule also needs to be gentler, because the predictor can drift into near-silence even while the phase estimate keeps updating.
- Calibration-seeded SPSA is a real step up from seed-only search on the current `140 Hz` path: it found a better short-lived candidate (`3.82 dB` best evaluated, `2.44 dB` confirmation mean), but still failed the short hold. Treat SPSA as a useful refinement layer, not a replacement for stability/geometry work.
- A smaller, more conservative SPSA schedule improved the `140 Hz` result enough to pass the short `3 dB for 2 s` gate (`4.09 dB` final hold), so the controller is now a viable refinement path. The remaining gap is extending the hold and keeping the gain while the geometry stays unchanged.
- The same tighter SPSA schedule failed hard on a `10 s` hold (`-5.99 dB` versus control), so short-hold success does not automatically transfer to long-hold stability. The current bottleneck is staying locked, not just finding a good candidate.
- Switching the SPSA winner selection to favor actual reduction first was directionally better, but it still did not salvage the `10 s` hold. Selection quality matters, but it is not the whole long-hold problem.
- A two-stage mid-hold relock did not rescue the `10 s` hold either. Hold-lock variants alone are not worth more optimizer time on this geometry.
- Breaking the `10 s` hold into repeated `2 s` chunks with relock between each chunk still only produced about `1 dB` of final reduction. More frequent checkpointing alone is not enough to hold the quiet spot in this geometry.
- Even more aggressive hold tracking, using `1 s` chunks and two relock rounds between chunks, only reached about `1.06 dB` over the full `10 s` window. The controller can track, but the current geometry still cannot hold a `6 dB` quiet spot.
- Choosing the strongest short-lived seed for the hold phase can improve the short-proof candidate, but it still does not solve the long-hold problem in this geometry. Seed selection helps search quality; it is not a stability fix.
- Re-anchoring the hold phase on every segment using raw phone phase telemetry did not improve the 10-second result in this geometry. Treat phase telemetry as a helper signal, not a standalone stability control.
- Adding a tiny SPSA relock step between hold segments still did not recover the 10-second hold. In this geometry, the long-hold problem is not solved by combining phase re-anchoring with a small relock.
- A stronger multi-round relock can improve the short-lived `140 Hz` candidate and some segment-level reductions, but it still does not carry the full `10 s` hold. Relock strength is helping search, not enough stability.
- Shortening the inner-loop relock score window can improve the local relock surface and surface stronger short-lived candidates, including visibly better `1 s` probe points, but it still does not produce a durable `10 s` quiet spot in this geometry. Use the shorter score window as a search aid, not a stability fix.
- Making the search tone-first is better aligned with the objective and can improve the best short-lived `140 Hz` candidate, but it still does not solve the long-hold problem by itself. Metric alignment helps the search surface; it is not a substitute for stability.
- A best-so-far hold guard can preserve a stronger local hold candidate and surface stronger segment-level probes, but in the current geometry it still ended with `0 dB` over the full `10 s` hold. Preserve the idea as a search helper, not a proof of stability.
- Freezing phase during hold can preserve the same candidate phase while still surfacing useful local relock probes, but in the current geometry it still ended with `0 dB` over the full `10 s` hold. Use it as a helper, not as the main stabilization strategy.
- When running the JBL source diagnostic, make sure the JBL Flip 5 is the active Mac output first. If the Mac is still routed to the built-in speakers, the phone can see a misleading floor-level signal and the diagnostic is not trustworthy.
- macOS can inherit the JBL Flip 5 as the default output route, so human-audible sanity checks should force `MacBook Pro Speakers` explicitly instead of trusting the system default.
- The deterministic phone/Mac prep now sets the Mac system output volume to `100` and records it in the setup report. Treat Mac volume as part of the checklist, not a remembered assumption, because a quiet anti-tone can look like a routing problem even when the phone still measures authority.
- The MacBook speaker path itself is healthy: a short `1000 Hz` tone sanity check on 2026-06-03 completed successfully and the mic saw the tone bin rise by almost `9 dB`.
- On the new 5 m source geometry, the calibration-seeded `140 Hz` SPSA path still finds a strong short-lived pocket, but the hold does not survive the current success gate. That points to hold stability, not source disappearance, as the remaining problem.
- The live `140 Hz` quiet-spot SPSA path can hold a `6 dB` reduction for `2 s` on the current JBL / Mac / Android setup when the final hold is measured against interleaved source-only control. That makes the short-hold target viable on the live path.
- The same live `140 Hz` quiet-spot SPSA path can also hold at least `6 dB` for `6 s` on the current JBL / Mac / Android setup when the final hold uses interleaved source-only control and 1-second frozen-phase segments. The long hold is now viable on the live path too.
- Even with the now-working 6-second hold, mild source variance is still a robustness problem: a `140 Hz` source frequency drift run failed the `6 dB for 6 s` gate, an amplitude-modulation run failed the same gate, and the combined drift-plus-modulation run only reached about `1.6 dB` tone reduction. Treat source variance as a separate robustness test, not as evidence that the base quiet-spot path is broken.
- Under phase drift, widening the anti-tone amplitude search and adding more adaptive rounds still did not make the hold durable; the broader search found local pockets but the final 6-second reduction still collapsed to roughly zero. Treat that as a hold-stability problem, not just a search-range problem.
- Even a gentler phase-drift threshold test did not rescue the hold: reducing the drift to `5 deg` at `0.02 Hz` still ended below control over the full `6 s` window. The current hold family is brittle enough that smaller drift alone does not make it viable.
- Shortening the hold segment to `0.5 s` and relocking more often did not rescue the hold either: the shorter-segment variant still ended at `0.0 dB` over the full `6 s` window. Cadence tweaks alone are not enough.
- Letting the hold follow local ascent is a better tracking rule than snapping back to the historical best, because it can preserve the current pocket of improvement through later relock rounds. Even so, in the current JBL/Mac/phone geometry it still ended below control over the full `10 s` window.
- On the LG_H870 dev-client build, the phone app stays stable when the mic meter is not started at launch; keep the mic-stream path opt-in until it is revalidated on-device.
- The older LG_H870 phone-tone setup could see an 80 Hz JBL Flip 5 tone clearly when the source path was healthy: `+37.6 dB` RMS mean vs pre-tone baseline on 2026-05-27.
- For the JBL Flip 5 quiet-spot setup specifically, source visibility is the gating issue: the current physical path does not reliably present an 80 Hz source to the phone across runs.
- The current JBL/MacBook/phone geometry is not sufficient for the target as tested so far. The 80 Hz authority gap and source-visibility sweeps both say more cancellation search on this exact setup is not worth time.
- For the narrowed `140 Hz` goal, the current setup can work: the quiet-spot search produced a `7.43 dB` reduction for `10 s` on 2026-05-27 with `140 Hz`, `0.105` amplitude, and `22.5 deg` phase.
- Phone mic telemetry/AGC can lag after a tone starts or stops. Future ANC scoring should include a settle delay after each playback or anti-noise change.
- Phone-feedback quiet-spot scoring needs a warm source-only baseline; otherwise the baseline can include startup ramp from about `-49` to `-20 dBFS` and make later candidates look falsely worse.
- A single warmed source baseline still drifts over a long phone-feedback candidate sweep; compare each candidate to a nearby source-only control instead of one global baseline.
- With interleaved controls, the first JBL/MacBook/phone 80 Hz grid only produced about `0.15 dB` best local reduction, so the previous sub-1 dB gains were mostly scoring drift rather than useful cancellation.
- At max Mac volume in the current geometry, MacBook source authority is insufficient at `80 Hz`: JBL-only measured `-18.0 dBFS` at the phone while best MacBook-only measured `-32.5 dBFS`, a `-14.5 dB` deficit. Do not spend more optimizer time on this exact geometry for the full 80/140/200 target.
- Reducing generated JBL source amplitude to `0.06` makes current geometry borderline at `80 Hz`: JBL-only `-26.1 dBFS`, best MacBook-only `-32.6 dBFS`, a `-6.45 dB` deficit. This is close enough to justify one reduced-source adaptive search before changing placement.
- Reducing generated JBL source amplitude further to `0.04` produced a transient `6.7 dB` 80 Hz quiet-spot candidate, but the 10s final hold only measured `0.31 dB`; candidate scoring must require repeatability over longer/repeated windows before treating a setting as real.
- At very low generated JBL levels, Bluetooth/source startup and phone estimator timing can make the first warmup look like room noise. Auto-frequency search should require a strong phone low-frequency confidence gate before scoring candidates.
- In the current geometry, generated JBL source amplitude `0.04` is below the reliable phone-estimation floor: a confidence-gated retry after 10s warmup saw only `45 Hz` at `5.22 dB` confidence and correctly aborted.
- Source visibility is not stable across sessions: a later confidence-gated `0.06` retry only saw `85 Hz` at `2.00 dB` confidence. Before more cancellation searches, sweep JBL source visibility and confirm the phone sees the intended source tone.
- A JBL-only visibility sweep at generated amplitudes `0.04,0.06,0.08,0.10,0.12` found no visible 80 Hz source at the phone. Treat the JBL output path/physical volume/placement as unverified before running more cancellation searches.
- The LG_H870 low-frequency estimator can freeze the JS app if it analyzes too many samples every heartbeat; decimating the mic analysis buffer kept the heartbeat and `low_frequency_estimate` live during the reduced-JBL adaptive search.
- A tone auto-lock controller can lock onto room hum around `60-108 Hz` if it starts when the target tone is absent; the analysis window has to overlap a real tone window, or the lock needs a stronger hum-rejection gate.
- Using the phone server's exact `play_tone` WAV as the reference signal can achieve a real feedforward win on the LG_H870, but only if the controller starts first and waits for the live command.
- The same phone-reference feedforward strategy generalized from 120 Hz to 1000 Hz and still cleared the 6 dB target, so the reference-source approach is worth carrying forward as a real candidate instead of a one-tone trick.
- The restored generic phone-reference controller also cleared 1050 Hz, so the 1000 Hz success was not an exact one-off and the simpler generic feedforward path is the version to keep.
- The current JBL/Mac/phone setup does not require a blaring source to remain useful. A half-source health check at `140 Hz` with generated source amplitude `0.08` still reported `source_visible=true`, `anti_visible=true`, and `all_have_authority=true`, so calmer source levels are a valid baseline for future predictive calibration and algorithm runs.
- Dropping the same health diagnostic to generated source amplitude `0.04` was too far: the source fell below the visibility gate (`source_visible=false`) even though the anti path still measured. Do not use `0.04` as the quiet default for this setup.
- A follow-up health diagnostic at source amplitude `0.06` stayed visible on both source and anti paths and was quieter than `0.08`, so `0.06` is the better quiet default for future runs on this geometry.
- The dedicated predictive launcher should fail fast if the quiet health diagnostic does not clear the visibility gate; continuing into the predictive hold with a dead source path only wastes time and tokens.
- On the current machine, `NoMachine Audio Adapter` is not a substitute for the intended room source. The predictive launcher validation stopped at the health gate because the required JBL-style source path was not visible, so the tracker itself is still unvalidated on the real room-speaker setup.
- The predictive launcher is still blocked by health-gate instability even after switching the gate to tone-magnitude visibility for the source path: the source can be healthy in one pass and absent in the next, and the anti path can also fluctuate. Treat the current JBL / Mac / Android geometry as not yet stable enough for a reliable one-shot predictive validation.
- The continuous predictive tracker improves materially when it keeps the search winner amplitude fixed and uses a shorter phase horizon, but it still needs stable source visibility to be meaningful. On the quiet `0.06` baseline, the predictive run now reaches the hold more reliably, but the matching frozen-hold baseline can still fail the health gate after retries.
- The quiet `0.06` source baseline is still marginal on this geometry even with bounded diagnostic retries. That means the fair predictive-vs-frozen comparison is still not deterministic enough to declare a final winner without either slightly relaxing the baseline or changing the physical setup.
- On the quiet `140 Hz` path, the tuned predictive tracker can find a better short-lived candidate than before, but it still loses to the frozen baseline on the final hold. The useful signal is that prediction can improve the search surface, not yet the long-hold outcome.
- Reusing the same successful diagnostic artifact for the frozen baseline makes the comparison cleaner than asking the source gate to rediscover the same marginal `0.06` state. For this setup, baseline reuse is a better comparison method than repeated gate retries.
- The experimental tone-seeded/path-aware branch did not improve the result and regressed badly; treat that detour as discarded unless there is a new reason to revisit it.
- In the current benchmark scenario sets, the simulation-capable realtime family does not separate cleanly except that `padasip_rls` is clearly the worst; `builtin`, `padasip_nlms`, and `padasip_ap` cluster together. Use simulation as a coarse filter, not a final ranking.
- The short realtime hardware sweep on the Mac mic/speaker pair only completes reliably at a short `2 s` / `44100 Hz` configuration. At that setting, `builtin` is the least bad, `nlms` is much worse, `rls` is unstable, and `ap` is also poor. Do not spend more optimizer time on realtime `rls` for this path.
- The path-aware tone benchmark on the Mac tone path beats hill-climb, but both still amplify the tone instead of cancelling it. Treat path-aware tone as a diagnostic branch, not as the current quiet-spot solution.

## 1000 Hz Reference Band

This section is about the older LG_H870 phone-tone/reference setup, not the JBL Flip 5 quiet-spot setup.

These are rough, device-specific `tone_mag_delta_db` ballparks for the LG_H870 setup, not calibrated SPL.

- `0 to 5 dB`: probably not working, or only leakage / a very weak trace.
- `5 to 15 dB`: weak or unstable; do not trust it as a good audible run.
- `15 to 30 dB`: tone is present, but audibility may still vary by session.
- `50 dB+`: clearly working and usually strong enough to treat as a healthy run.
- `80 dB+`: very strong clean-start diagnostic run.

## When to Add More

- Add a new bullet when the finding is repeatable or changes a default assumption.
- Do not add one-off observations here unless they changed how we run experiments.
