# 0002: Solve for the anti-tone on a shared sample clock

Status: accepted. Date: 2026-12-21. First run on hardware 2026-12-22 at 180 Hz, see
[the experiment note](../experiments/2026-12-22_16-13_first_phasor_solver_runs_180hz.md).

## Context

- The tone generator restarted its phase at every audio block, so the source and
  anti-tone came out at different frequencies (172 Hz and 188 Hz in the committed
  recordings). Earlier search results therefore say nothing about what is achievable.
- The phone measured phase from the start of each window, so phases from two windows
  could not be compared.
- The controller searched over amplitude and phase instead of using the measured
  effect of its own output.

## Decision

- The phone counts samples continuously and reports phase relative to sample 0.
- `src/phasor_control.py` fits the source's drift, probes once to get the speaker
  path, solves for the anti-tone, then corrects it and its frequency.
- `src/phone_loop_sim.py` models delay, window averaging, noise, stale readings and
  two speaker clocks, so changes can be compared before using the rig.

## Consequences

- The phone app must be updated before `scripts/run_phone_solve.py` can run.
- One tone only, in a fixed geometry.
- A reading can be 1.5 s old, so the runner waits for a window recorded after its last
  command. That makes each step about 4 s.
- At that pace, simulation shows the controller failing once the two speaker clocks
  differ by about 0.015 Hz at 180 Hz (about 80 ppm). Real speakers may be near this.
  Faster, timestamped readings from the phone would raise the limit.
- It cannot cancel without the shared clock.
- A dropped audio buffer on the phone would shift the sample count unnoticed. The
  controller would see a jump and recalibrate.
- The older search and tracker scripts are kept but not updated to use this.

## Addition: several tones

`HarmonicController` runs one controller per tone and splits the amplitude limit between
them. The phone reports the extra tones from the same window as the main one. A tone the
source barely produces is left alone. A given clock difference in parts per million is a
larger difference in hertz on a higher tone, so overtones are lost before the main tone.
