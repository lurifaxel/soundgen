# Audio algorithms

This guide explains the stages in [the LikeC4 model](anc.c4). Start with the phone-guided tonal pipeline.

## Exploring the diagrams

Open the application view, then a subsystem such as **Phone-guided tonal cancellation**.
Each stage has a **details** view showing its internal responsibilities and their logical dependencies.
Use the view selector to open a stage directly. Select a detail to read its source location.
The arrows within a stage describe data dependencies; they do not imply that every step runs once in order.

From this directory, run `npm ci` followed by `npm run dev` to open the local viewer.

## Sound and phase

Two waves at the same frequency add at the microphone. A wave with opposite phase can reduce their sum.

A phasor represents one sinusoid as a complex number. Its magnitude is amplitude. Its angle is phase.

For a source phasor `s`, speaker path `h`, and command `u`, the ideal residual is `s + h*u`.
The ideal command is `u = -s/h`. A path includes gain and phase delay at that frequency.

A small position change can rotate the phase. Cancellation at one microphone does not establish cancellation at either ear.

## Phone-guided tonal cancellation

**Purpose:** Reduce stable tones at the phone microphone. Start with [session.py](../../noise_cancelling/session.py).

**Inputs:** Raw phone audio, its sample rate, timestamped tone readings, and speaker limits.

1. [find_tones](../../noise_cancelling/listen/tones.py) removes the mean and applies a Hann window.
2. A zero-padded FFT estimates spectral peaks. Peak prominence and spacing reject weak or duplicate candidates.
3. [Readings](../../noise_cancelling/listen/readings.py) convert level and phase into complex phasors on the phone sample clock.
4. [The controller](../../noise_cancelling/solve/controller.py) fits phase drift from baseline windows. Unsteady tones remain in the listening state.
5. Probe mode plays a bounded test tone. The change from the predicted source estimates the speaker path.
6. Reuse mode instead uses [calibration](../../noise_cancelling/solve/calibrate.py). Opposite probe phases remove a steady background from the path estimate.
7. [The path model](../../noise_cancelling/solve/path_model.py) separates bulk delay and clock drift before interpolating frequency responses.
8. The controller divides the negative source by the path. It limits the command and corrects using each fresh residual.

**Feedback:** [The follower](../../noise_cancelling/track/follow.py) waits for windows after command changes. Small phase turns trim frequency. Repeated poor progress triggers recalibration.
[Watching](../../noise_cancelling/track/watch.py) can add new tones. On/off/on recordings check reduction independently.

**Limits:** FFT padding does not create new information. Short recordings, nearby tones, clock resets and changing geometry degrade estimates.
Reuse needs a matching clock and measured frequency range. Speaker limits prevent arbitrarily strong commands.

## Local always-on mode

**Purpose:** Explore cancellation using the Mac microphone and speakers on one sample clock.
Start at [live.py](../../noise_cancelling/always_on/live.py).

**Inputs:** Local microphone samples, played commands, saved settings and optional listener feedback.

1. Low-pass and downsample the microphone signal for analysis.
2. Subtract the predicted contribution of the speakers to estimate the room sound.
3. [Tone discovery](../../noise_cancelling/always_on/take.py) looks for persistent peaks. It can inspect quieter gaps during speech or music.
4. [Speaker tests](../../noise_cancelling/always_on/speaker_test.py) alternate bounded probes and silent windows. Neighboring silent windows estimate the background.
5. [The tracker](../../noise_cancelling/always_on/follow.py) updates each phasor and pitch using measurement uncertainty.
6. [The decision stage](../../noise_cancelling/always_on/decide.py) chooses limited speaker commands. It fades uncertain or lost tones out.

**Feedback:** [The growth guard](../../noise_cancelling/always_on/growth.py) watches estimated source growth. It can silence playback and listen again.
Repeated suspected feedback retires a tone or stops the app. [Saved settings](../../noise_cancelling/always_on/saved.py) retain listener adjustments by pitch and location.

**Limits:** Echo subtraction depends on the estimated path. A path error can look like a louder source.
A quiet Mac microphone can coexist with louder ears. Saved settings depend on placement and device.

## Ear targeting

**Purpose:** Estimate the noise and each speaker at the ears, then aim using local reference measurements.
Start at [ear_aim.py](../../noise_cancelling/solve/ear_aim.py).

**Inputs:** Phone recordings at each ear, simultaneous Mac microphone samples, and known speaker commands.

1. Play silent and individual speaker windows. Repeat at another phase to check the response.
2. Estimate clock drift and subtract interpolated background from the test windows.
3. Fit speaker responses and the noise relationship at each ear using the recorded measurements.
4. Choose left and right commands to reduce the estimated ear residuals while limiting output.
5. [The ear follower](../../noise_cancelling/solve/ear_follow.py) checks local responses and can dip or silence output when assumptions fail.

**Feedback:** [Guided runs](../../noise_cancelling/first_run/run.py) record events and checks. Camera estimates can support re-aiming.
Listener tuning can adjust timing and strength. A fresh ear measurement provides stronger evidence than a position estimate.

**Limits:** Head movement changes acoustic paths. Local feedback cannot directly measure the ears after the phone moves.
Two speakers cannot independently control every point in space.

## Waveform prediction

**Purpose:** Explore broadband cancellation beyond stable tones. See [predict.py](../../noise_cancelling/solve/predict.py).

**Inputs:** Measured speaker paths, reference samples and ear noise recordings.

1. [Calibration](../../noise_cancelling/solve/predict_calibrate.py) plays sweeps and records the phone and Mac responses.
2. Align clocks and estimate impulse responses from the sweeps.
3. Fit finite impulse response filters for both speakers using the measured paths.
4. Convolve the reference with the filters and constrain output using a guard.

**Feedback:** The streaming path monitors the microphone and fades output when its limit is exceeded.

**Limits:** Sound must reach the reference early enough to predict the ear signal. Delay, path mismatch and unpredictable noise limit reduction.

## Experiments and evidence

[Simulation tools](../../noise_cancelling/room/) model propagation, echoes, heads and speaker limits.
The [drift comparison](../../scripts/run_local_secondary_baseline.py) adds a bounded secondary tone to a matched source.
The [offline replay](../../scripts/simulate_glide_secondary.py) compares steady and drifting cases with and without that tone.

Score timed windows against off recordings before and after playback. Check guard events and timing traces.
A drifting baseline or a control without established reduction cannot establish a secondary effect.

[Masking](../../noise_cancelling/masking/run.py) shapes soft noise from measured band power. It covers perceived noise without cancelling its waveform.
[Hum hunting](../../noise_cancelling/hunt/serve.py) displays phone measurements to help find quieter locations.
