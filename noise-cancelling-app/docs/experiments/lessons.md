# Experiment Learnings

This is the short, reusable memory for experiment work. Keep it to durable findings, not per-run notes.
Some items below are from older LG_H870 phone-tone or phone-reference experiments, not the JBL Flip 5 quiet-spot setup. Keep setup context attached to each bullet.

## Current Learnings

- 2026-12-31, simulated on 190 recordings: `noise_cancelling/limit.py` is the yardstick. At best 74 to 83 get 1 dB(A) quieter with the built-in speakers (200 to 52 ms delay), 171 with no delay at all. Listening longer, fainter or more tones gain almost nothing; continuous following took ear mode from 21 to 52 of 104.
- 2026-12-28, Core Audio `--list` on the main Mac (44.1 kHz): most built-in delay is `kAudioStreamPropertyLatency`
  (speakers 639 smp / 14.5 ms of 17.6 ms; mic 1328 smp / 30.1 ms of 31.8 ms). `External Headphones` drops stream
  latency to 24 smp (0.5 ms; 3.6 ms total). Do not tune buffers or hog mode to beat built-in speaker DSP; use analog
  wired I/O on the jack or a USB interface.
- On 2026-12-28, a two-Mac test with an iPhone found that the short speaker check rejected a setting from a different volume.
  At volume 40, a fresh setting started both tones in 6.2 s. The glide fell from 7.4 to 2.8 dB reduction late.
- In the 2026-12-28 simulation, the raw Mac level threshold fired on the steady control and missed the first louder listening window.
  Use the phone's off/on measurement to check the listening point directly.
- 2026-12-27, simulated: for rushing noise only delay helps (a neural predictor added nothing). A wired mic by the noise and speakers on the headphone jack, about 8 to 10 ms if the jack's input is as fast as its output (not measured), helps 4 to 8 of the airy ten; built-in audio (52 ms) none.
- 2026-12-27, simulated: a saved measurement plus two slides (timing, strength) is within 2 dB of a fresh one after the Mac moved up to 10 cm (150 Hz) or for a pitch 1 Hz off, not for a pitch 10 Hz off. On saved ear data, measurements at other pitches give no usable first guess.
- 2026-12-27, simulated and measured ears: by ear, sliding until quietest (timing, level, timing) beats answering "which is quieter", above all for a listener who only notices a 3 dB step. Measuring one ear, or one neutral spot, and using it for both is not worth it.
- 2026-12-27, simulated: tones to 900 Hz can follow a moving head if about 5 to 9 guided places per ear are measured with the head moved there (not the phone swept about a still head): 4 to 9 dB within 8 cm at 900 Hz; moving without stopping does not work well. Camera error past 2 cm and lag cost most (`live_cancel.py --ears --spots`).
- 2026-12-27, simulated: a microphone by the noise into the Mac itself helps 6 to 13 of 48 at the delays measured (114 to 192 ms), 25 to 34 at 10 ms, which no one has measured on the Mac (`scripts/delay_probe.py`). The airy ten need about 3 ms.
- 2026-12-27, simulated, 187 recordings: fridges and freezers most often have a drone to remove (26 of 34), transformers already work, fans, vents and small pumps are mostly airy. Close-up recordings understate what cancelling does: behind a made-up wall the share that can lose 1 dB(A) goes from about a third to two thirds. The dB(A) verdict says no to many sounds whose drone would still get clearly fainter.
- 2026-12-27, simulated: tones up to 900 Hz lose about 10 dB with the head where it was measured, 4 to 6 dB at 4 cm, and past 8 to 13 cm (600 to 900 Hz) get louder. No aiming trick widens that; turning them down by what the camera sees does no harm (`solve/ear_positions.turn_down_high_tones`).
- 2026-12-27, simulated on 48 recordings: airy noise is out of reach of the Mac alone at any delay (the airiest 10 stay under 1 dB). A microphone by the noise with about 3 ms to speakers by the head makes 38 of 48 clearly quieter, 8 of those 10; sound above 1.2 kHz caps the rest (`simulate_airy`).
- 2026-12-27, simulated: fading the anti-tones down on a rustle costs quiet and buys almost nothing once their level is capped at what was measured. A hum that gets twice as loud still trips the runaway guard, which ends the night's cancelling.
- 2026-12-26, simulated: a Mac on a bedside table gains about 17 to 21 dB at 100 to 300 Hz at the upper ear of a side sleeper (9 to 11 after a 10 cm shift), but 5 to 7 dB on the worse ear on the back unless a speaker stands on the other side. It needs speakers well louder than the hum, and the Mac's microphone cannot tell that the head moved.
- 2026-12-26, simulated: the recorded fridge, freezer and transformer can lose only 4 to 5 dB(A) as whole sounds, and the fans tried under 2 (except one rumbling at 62 Hz, below the Mac's speakers). A buzz at 150, 300 and 450 Hz loses about 20 dB(A) in ear mode with all three tones and under 2 with one. Test with `sounds/buzz-150Hz.wav`; ear mode's following, not its calibration, is what holds it back on wandering recordings.
- 2026-12-26, simulated and one real run: one ear measurement keeps 6 dB (median room) to about 25 cm of head movement up to 150 Hz, 16 cm at 200 Hz, 13 cm at 250 to 300 Hz. Correcting the speaker paths by camera distance gains nothing. Separate holds have unrelated common phases: turn them by their speaker paths before blending.
- 2026-12-26: the phone's browser over Wi-Fi does the microphone's job (22.5 dB at 200 Hz, 16.9 dB at 100 Hz, one spot), though it records about 20 dB quieter than the native app: compare the phone only with itself, never with the Mac's microphone level.
- 2026-12-26, simulated: a phone by a steady hum or on the shoulder gains about 1 dB or less in ordinary cases (5 dB only if the Mac-to-ear level drifts 30%). By a noise, only a wired microphone with a few ms of delay pays.
- 2026-12-26: at 100 Hz the Mac at volume 40 only about matches a room tone and the run fails; let the volume follow the measured reach (`first_run/loudness.py`).
- 2026-12-25: a linear model of the measured paths with 15% error on each reading matches the up-close runs within 4 dB (fitted to them). From it: try the 100 Hz hum before more 400 Hz runs (it survives head movement), ideally with two speakers beside the head.
- 2026-12-25, simulated, steady tones: two speakers beside the head add 2 to 5 dB over the Mac's and need no code; microphones worn at the ears add about 20 dB; a third or fourth speaker or microphones that stay put add little.
- 2026-12-25, simulated: a fan's rush needs a microphone by the noise whose lead exceeds the whole delay. About 3 ms electronics, 2 m of lead and speakers near the head give 22 dB (15 after a 2 cm move); with the Mac's own microphone at most 5 dB, with its speakers at most 11.
- 2026-12-24: before a live run, run `scripts/practice_run.py`: the whole `first_run.py` in made-up time on a desk built from real measurements. Add each new live failure as a scenario.
- 2026-12-24, simulated: at the ears, the limit is where the head is, not how exact the aim was at the phone. Even a faultless reading at each ear again gains only about 1 dB.
- 2026-12-22: lock time was mostly waiting for readings. Short readings on their own endpoint cut a new noise from about 50 s to 7 to 10 s. Time the reading path before tuning the controller.
- 2026-12-22: `run_quiet.py` finds and cancels steady tones without being told them: 25 to 28 dB over 50 to 2000 Hz for a moderate hum, held for ten minutes (Pixel 10 / JBL Flip 6 / MacBook, one mic position).
- The MacBook speakers run out of bass near 100 Hz; a tone the anti speaker cannot match limits the whole result. Lower the test noise before blaming the controller.
- Quiet room noise here is not steady enough to cancel. The controller must stay silent then; the first version made it louder.
- Tests are blocked from the live phone server (`tests/conftest.py`) since a test run once spoiled a hardware run.
- 2026-12-22, Pixel 10 / "Huset JBL Flip 6" / MacBook: the two speakers differ by about 0.001 Hz, and `run_phone_solve.py` cancels a steady 180 Hz tone at the phone by about 35 dB (raw audio). Spatial extent is untested.
- Confirm a solver's telemetry reduction with raw audio, anti on/off/on while the source keeps playing (`scripts/verify_phone_solve.py`). A source that stopped would also look like a large reduction.
- **Read first:** every phone rig measurement made before 2026-12-21 used a tone generator that restarted its phase at each audio block. The source played at 172 Hz and the anti-tone at 188 Hz instead of 180 Hz. Treat the reduction figures, preferred phases and geometry conclusions below as invalid.
- Check that a speaker produces the requested frequency before tuning anything against it.

- The experiment note for each run stays in `docs/experiments/YYYY-MM-DD_HH-MM_<slug>.md`.
- The skill should stay generic; specific findings belong here or in the relevant experiment note.
- A one-shot experiment wrapper is only reliable if it knows the experiment output root it should inspect afterward. If it guesses the wrong root, it can read a stale report from another family and make the run look inconsistent.
- Raw-audio artifacts should be resolved from the phone server's `/api/state` run directory, not from the heartbeat. The heartbeat is good for readiness, but it does not carry the artifact root needed to find uploaded WAVs.
- The raw-audio hardware rerun proved the artifact path matters: once the report pointed at the actual uploaded WAV, the result became trustworthy enough to use for controller diagnosis.
- A centered short raw-audio window around the middle of the capture is a better default than the full capture for replay and scoring. On the 180 Hz hold, the 200 ms centered window gave stable tone phase and magnitude estimates from the real WAVs.
- The short-window extractor works, but it does not rescue the current 180 Hz hold: sweeping raw windows from 50 ms to 1 s still left candidate worse than control on tone reduction. The failure is the control law, not just the window length.
- The complex tone-error replay helper is the right shape for software-only iteration: it uses the rescored raw capture pair and can produce a bounded update from the real WAV coefficient, which is more informative than heartbeat telemetry.
- In the 10-pass 180 Hz control-law search, the normalized complex-step direction was the strongest replay candidate, while pure phase-step and amplitude-step variants did not improve the fixed recorded run.
- The 180 Hz final-hold report can be replayed directly from `final_score.local_control_score.raw_capture` and `final_score.raw_capture`; it is not limited to sweep-style frequency reports.
- In the current JBL/Mac/phone geometry, `180 Hz` is the strongest repeatable quiet-spot candidate we have, but the best short result is still only about `5.08 dB`, below the original `6 dB` pass threshold.
- The path-aware seed for `180 Hz` can look good in confirmation around `0.045 @ 354.15 deg`, but the final predictive hold can still collapse badly. Treat the seed as a starting point, not as proof of a stable hold.
- In the latest seeded predictive run, the tracker updated but froze under `low_confidence` after ten updates. That is a tracker/authority problem, not just a missing search neighborhood.
- In the failed `180 Hz` predictive hold, tone confidence clustered around `0.54` while the tracker gate was set to `1.0`. That gate was too strict for the saved artifacts, and it caused the tracker to freeze instead of iterating.
- The replay-winning normalized complex-step tracker was not actually wired into the live predictive hold at first. Making that path explicit is a real software improvement, because the live hold now uses the same update family that replay favored.
- With the lower confidence gate, normalized complex-step replay no longer freezes.
- The uncapped step can still drive amplitude to the maximum.
- Cap the live complex step from the configured amplitude step, so replay can update continuously without saturating.
- The complex-step live path still needs the same best-candidate bookkeeping as the phase-based path.
- Otherwise the tracker can skip its relock logic and only appear to adapt.
- A relock should decay amplitude a little instead of snapping back to the exact best candidate amplitude.
- That gives the tracker a small overshoot buffer when tone magnitude worsens.
- PortAudio visibility is a hard prerequisite for live 180 Hz validation.
- If `JBL Flip 6` does not resolve in `sounddevice`, stop before the hold phase.
- A broad low-frequency peak can land near `190 Hz` during a `180 Hz` hold.
- The tracker should prefer the target-frequency band when available.
- This avoids steering from a nearby peak that is stronger than the actual target tone.
- The offline replay harness must use the same tracker builder as the live hold.
- Otherwise replay can validate a stale tracker path that is no longer what hardware will run.
- Saved tracker reports should fall back to the stored score summary when raw WAVs are missing.
- That keeps replay and control-law analysis useful after cleanup removes the raw files.
- A 30 second hold can contain many repeated heartbeat samples with one telemetry timestamp.
- The tracker must reject repeated telemetry keys.
- Otherwise it integrates the same measurement repeatedly and creates artificial drift.
- Promoting the replay-winning normalized complex-step update into the live tracker did not fix the live `180 Hz` hold. The rerun still collapsed badly and the tracker only managed four updates before freezing repeatedly.
- Preferring the quieter candidate on ties improved the live `180 Hz` hold compared with the louder tie-break, but it still did not produce a stable quiet spot. When scores are flat, select the quieter amplitude.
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
- For speaker probes, there are three loudness layers: tone amplitude in software, Mac system output volume, and physical speaker loudness in the room.
- In the current setup, `SwitchAudioSource` can select the JBL output and mute/unmute it, but it does not expose a JBL-specific volume control.
- For the JBL probe path, use `Tone volume` for digital amplitude and `Mac output volume` for macOS loudness; any JBL physical knob remains a manual hardware setting.
- For the JBL source path, `--source-amplitude` is the real software loudness control. It is the source tone volume.
- For the Mac probe path, `--mac-output-volume` sets the system loudness before the tone reaches the selected speaker.
- The GUI should label those controls distinctly so the JBL source amplitude is not confused with the Mac output volume.
- The speaker source probe must enable the phone mic meter before measuring. Otherwise the run can succeed at the script level while still reporting `None` for the phone-side dB values.
- The speaker source probe also has to wait for the mic meter to become ready after enabling it. If it starts ambient scoring too early, the report can show a real source tone but `None` for the ambient baseline.
- The speaker source probe should measure the exact requested frequency bin. If it falls back to the low-frequency peak estimate, `tone delta` can collapse to zero even when the speaker is clearly audible.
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
- On the `180 Hz` path, `0.04` is still visible and authority is usable, so it is a valid quiet diagnostic floor, but the live quiet-source validation still failed. A quieter source can help the measurement setup; it does not by itself stabilize the hold.
- The software-selected `180 Hz` quiet-source candidate changed when the source-control WAV changed, but the live hold still failed. Software seed selection helps the search story, not the live stability problem.
- Raw-audio scoring for the live `180 Hz` candidate path fixed the flat ranking problem and changed the candidate ordering materially, but it still did not stabilize the final hold. A better score signal helps the search, but controller stability remains the bottleneck.
- In the quiet-source `180 Hz` runs, the best live candidate around `0.006258 @ 191.173799 deg` repeated cleanly in confirmation, yet the predictive hold still collapsed. Repeatable confirmation is necessary, but it is not sufficient for a stable hold.
- The same `0.006258 @ 191.173799 deg` `180 Hz` candidate can repeat cleanly across five confirmation passes, so the candidate is not the limiting factor anymore; the hold still fails because the controller loses stability later.
- Adding a confidence gate to the predictive tracker can reduce how badly the hold collapses, but it does not by itself solve the hold. On the 2026-06-05 gated run, the predictive hold improved from a large negative collapse to a small positive tone reduction, yet it still failed the 10-second gate and remained worse than the fixed-hold comparison.
- The interleaved fixed-hold comparison is a better ceiling than the predictive hold for this geometry. If the tracker lowers the score below the fixed-hold baseline, the next fix should be less aggressive updates or better authority balance, not more search breadth.
- Final-hold raw captures need a longer upload wait than the search windows. A short timeout can leave the report pointing at incomplete WAV artifacts even when the mic capture itself is healthy.
- Even a longer final-hold wait may not make the interleaved fixed-hold raw-capture path trustworthy. If the final raw WAVs remain incomplete, the comparison shape itself needs revision rather than just more waiting.
- The fixed-hold comparison is more trustworthy when control and candidate raw captures are separated instead of interleaved. Interleaving can still leave the raw capture lifecycle fragile even when the telemetry result looks good.
- The quiet-spot final raw capture should not rely on a single timer callback. A buffer-driven upload fallback and an explicit upload deadline in heartbeat status make the lifecycle easier to debug and less likely to stall through a long hold.
- If a source-visibility sweep shows `-120 dBFS` at every amplitude, stop blaming the hold logic. The source path or physical setup is the blocker.
- A controller can have good repeatability in short confirmation windows and still fail the 10-second predictive hold. Do not treat confirmation-repeat success as evidence that the hold is solved.
- In the current measurement-only quiet-spot path, there is no phone-side media-volume control to tune. "Phone volume" only mattered in older phone-tone/reference experiments, so for JBL/Mac/phone quiet-spot work the useful defaults are source amplitude and Mac output volume.
- In the current measurement-only quiet-spot path, faint anti-tone should be treated as a real authority failure mode before blaming the controller. Source amplitude and Mac output volume are the meaningful knobs.
- The dedicated predictive launcher should fail fast if the quiet health diagnostic does not clear the visibility gate; continuing into the predictive hold with a dead source path only wastes time and tokens.
- A healthy PortAudio device listing is not enough by itself. The health diagnostic can still fail the source gate at low amplitudes even when `sounddevice` sees `JBL Flip 5`; if that happens, tune the visibility check before assuming the hold is ready.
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
- The raw-upload diagnostic can arm a capture successfully while still never receiving a mic buffer, even with a louder Mac-side tone. The next probe needs to verify the audio callback itself, not just the upload layer or the command sequencing.
- A fresh phone-app relaunch can be the difference between a dead raw-capture path and a working one. In the 2026-06-05 recovery rerun, force-stopping the app and relaunching it made the mic callback fire and the raw capture upload succeed, with `[mic-buffer]` logs showing `ArrayBuffer(9600)` buffers at the expected `48 kHz` / `0.1 s` chunk size.
- For the `180 Hz` predictive path, raw capture has to cover the steady-state score window, not just the first `0.1 s` after arming. A `0.5 s` raw capture window finally produced non-silent raw WAVs in the predictive rerun; shorter windows were still valid uploads but they scored as silence and hid the real controller failure.
- Once raw scoring is aligned to the score window, it can disagree with the telemetry path enough to expose controller failure cleanly. In the latest `180 Hz` rerun, the raw-scored final hold was still worse than control by `12.4 dB`, so the issue is controller/authority stability, not capture plumbing.
- The secondary-path calibration report is now a valid seed source for the 180 Hz launcher, but the report-derived direct anti-tone candidate still did not fix the live hold. Seed discovery is no longer the main blocker; controller/authority stability still is.
- The JBL Flip 5 can still auto-power-off while connected to power. A short, very quiet periodic burst is a better keep-alive pattern than leaving the speaker silent during long work sessions.
- On the LG H870 Android phone, the `mic` and `camcorder` `MediaRecorder.AudioSource` values are not accepted as live mic sources: the app stays on the previous source instead of switching, so the explorer's source-confirmation gate rejects them and the tone probe is skipped. The explorer's default source list and `--sources` parser now drop them with a warning; see `docs/experiments/2026-06-09_09-01_phone_mic_mode_full_sweep.md` for the full 7-source ranking.

- 2026-12-24, MacBook: a stall of the audio stream leaves the delay longer for good (30 to 42 ms), so measured speaker paths stop holding. Keep the default latency (`low` stalled within 3 minutes, twice out of two tries) and stop cancelling on a stall.
- 2026-12-31: the real Mac's stalls move both timestamps by the same, and the speakers are that much later (checked
  against path readings of 28 December). A measured path can be turned by it (`MacAudio.late_sec`), not measured anew.
- 2026-12-27: open every duplex stream with `play/mac_audio.open_duplex`. `predict_ears.py` asked for `latency=0.0` and stalled 15 times in its first run.
- 2026-12-24: a tone near the noise floor wanders by its own size. A check that divides by its level (the distortion test) then fails on nothing and can cost most of the reduction. Judge faint tones against the loudest one.
- 2026-12-24: a phone server left running from another copy of the code saves the phone's recordings there. The setup now restarts it.

## 1000 Hz Reference Band

This section is about the older LG_H870 phone-tone/reference setup, not the JBL Flip 5 quiet-spot setup.

These are rough, device-specific `tone_mag_delta_db` ballparks for the LG_H870 setup, not calibrated SPL.

- `0 to 5 dB`: probably not working, or only leakage / a very weak trace.
- `5 to 15 dB`: weak or unstable; do not trust it as a good audible run.
- `15 to 30 dB`: tone is present, but audibility may still vary by session.
- `50 dB+`: clearly working and usually strong enough to treat as a healthy run.
- `80 dB+`: very strong clean-start diagnostic run.

## Whole Hum In Live Mode (replay, 2026-12-26)

- The recorded fridge, transformer and freezer have at most 2 to 5 dB(A) to give as whole sounds: most of them
  wanders. A hum of steady tones gives 18 dB(A) with five tones against 0 to 3 with one.
- Close beating tones (the fridge) would need the delay from phone to speaker down to about 0.3 s; it is over 1 s.

- A shorter delay, or the Mac's microphone, would help only the fridge: at best about 2.5 dB(A) with 0.26 s
  from reading to sound and prediction (`simulate_delay.py`). Freezer and transformer are within 0.5 dB already.

## Reusing A Calibration

- A saved calibration only fits an unmoved desk: in simulation about 1 cm of the Mac, the noise or the head
  costs more than 3 dB at 200 to 500 Hz. The speaker test cannot tell; only the phone at the ear can.

## Beyond Steady Tones

- Predicting from the Mac's microphone cancels tones, not rushing noise: in simulation 6 dB needs a
  resonance at most 0.5 Hz wide at 50 ms delay and 1 to 5 Hz at 10 ms. A lower delay does not change what
  the product can do.

## Saved Paths Are Half Of What Aiming Needs

- Speaker-to-ear paths can be saved; the hum at the ears cannot. A hum that was not calibrated needs a
  microphone near the ears, so saving paths at every pitch removes no hold. It was not built.

- A 100 Hz hum as loud as the room's fails with the Mac's speakers mostly because they reach the level limit, not because the measurement is off: sit close. At 400 Hz it is the measurement. (Simulated, 2026-12-25.)

- A hum gets clearly quieter to a listener only if its steady tones are most of the sound: 3 dB(A) needs about 55% (`hum_check.py` prints it). Fans and most fridges do not. (Simulated, 2026-12-25.)

- A recording's main "tone" can be several tones a fraction of a hertz apart (the fridge: 195.15, 195.41,
  195.56 Hz). Live mode then gains nothing. Check the spectrum before choosing a test hum. (Measured, 2026-12-26.)

- Better prediction does not make up for the live mode's 1.2 s delay: on unrepeated audio no predictor gained
  2 dB(A) there. Only the fridge gains much from less delay (3.5 dB at 0.26 s). (Offline, 2026-12-26.)

## When to Add More

- Add a new bullet when the finding is repeatable or changes a default assumption.
- Do not add one-off observations here unless they changed how we run experiments.

- A short recording looped in the ear desk breaks its tones at the seam and can show no gain on a tone that
  unbroken fades by 14 dB. The desk now runs steady tones on (`loop_sound`). (Simulated, 2026-12-31.)
- A covering noise that scored well on talk sounded worse to axel (2026-12-31). Level-based masking scores do not
  predict preference: let ears hear a preview before building.
