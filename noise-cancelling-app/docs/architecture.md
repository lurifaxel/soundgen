# How a tone gets cancelled

A speaker next to you makes a steady tone. The MacBook plays the same tone turned upside
down, so that the two add up to nothing at the microphone. The hard part is that the sound
takes an unknown time, and changes level, on its way from the MacBook to the microphone.

```mermaid
flowchart TD
    L[listen: find the tones] --> S[solve: learn the speaker path,<br>work out each anti-tone]
    S --> P[play: put them on the speaker]
    P --> T[track: read the result,<br>correct, take on new tones]
    T --> P
    T --> C[check: record with anti-tones on, off, on]
```

## Where each step is

Start at [`session.py`](../noise_cancelling/session.py): `cancel_noise` is the whole run in order.

| Step | Question it answers | File in `noise_cancelling/` |
| --- | --- | --- |
| listen | Which tones are there? | `listen/tones.py` |
| listen | What are one tone's level and phase right now? | `listen/readings.py` |
| solve | What should the speaker play against this tone? | `solve/controller.py` |
| solve | How does the speaker sound at the microphone? (`--mode reuse`) | `solve/calibrate.py`, `solve/path_model.py` |
| play | Making the sound | `play/players.py`, `play/devices.py` |
| track | When is each tone due a correction? | `track/follow.py` |
| track | Has a tone appeared or stopped? | `track/watch.py`, `track/anti_tones.py` |
| check | How many decibels were gained? | `check/on_off.py`, `check/levels.py` |

## Around the steps

| Part | What it does |
| --- | --- |
| `hunt/` | The hum hunter: a page on the phone that shows the hums around it, says which could be made quieter and saves spots; `scripts/hum_hunter.py`. |
| `masking/` | A soft sound that covers up a noise instead of cancelling it; `scripts/mask.py`, `Mask.command`. |
| `phone/` | The phone app records and measures; `phone/client.py` is how a session asks it. |
| `phone/server/` | A small web server on the Mac that the app talks to over the USB cable. |
| `phone/web/` | The same job as a web page on the phone, over Wi-Fi; `scripts/web_phone.py` serves it. |
| `phone/hosted/` | The same page published on Vercel, which connects straight to the Mac (`phone/web/hosted.py`). |
| `gui/` | A small window over a session; `scripts/run_gui.py` opens it. |
| `window/` | The app's window over the guided run: hold instructions, the reduction at each ear, on, off and Stop, live sound levels and the tracked ears; `scripts/app_window.py` opens it. It types into `first_run.py` and reads its events. |
| `testbed/` | Sets up volume, cable ports, server and app before a run. `testbed/prepare.py`. |
| `play/loop.py` | A recording of a hum made into a loop to play as the noise; `scripts/make_hum_loop.py`. |
| `play/noise_player.html` | A page that plays the recorded hums or a tone from another computer; `scripts/noise_player.py`. |
| `simulate.py` | The control loop against a made-up room, for trying changes without hardware. |
| `simulate_ears.py` | What a listener's ears hear, for different ways to aim the anti-noise. |
| `simulate_estimates.py` | How well the ears' sound can be worked out from other microphones. |
| `room/` | The made-up room for both: a head, echoes and how loud the MacBook can play. |
| `solve/ear_aim.py`, `solve/ear_follow.py` | Aim at the ears after a calibration. |
| `solve/speaker_paths.py` | Notice when the MacBook microphone comes to hear the speakers differently. |
| `always_on/`, `simulate_always_on.py` | Quiet low hums with no calibration, all the time: what to play once a second, when to check the speakers anew (`recover.py`, `spot_check.py`), and how often the guess helps or harms, and keeping at it through music and talk (`simulate_always_on_through`). Live: `scripts/always_on.py` (`always_on/live.py`), rehearsed on a made-up Mac. |
| `live_ears.py`, `live_ears_measure.py`, `live_ears_run.py` | Live mode that moves the quiet spot between the phone and the ears, one ear or both, and its setup on the Mac; `scripts/live_cancel.py --ears`. |
| `live_ears_beside.py` | The phone lies beside the head: one measurement there, then cancel there (`scripts/phone_beside.py`). |
| `live_ears_sweep.py`, `solve/sweep_fit.py` | Measure the ears by one slow sweep of the phone beside each, placed by the camera (`--sweep`). |
| `live_ears_saved.py` | Keep the measured ears for later runs, and check that they still fit. |
| `solve/steady_follow.py` | How live mode follows the noise at the ears: by its turning alone, at a held level. |
| `ear_session.py`, `ear_rig.py`, `play/mac_audio.py` | The session that does that on hardware; `scripts/run_ears.py` starts it. |
| `predict_ears.py`, `solve/predict.py`, `solve/predict_calibrate.py`, `play/predict_stream.py` | Quiet a noise at the ears by predicting its waveform instead of following tones; `scripts/predict_ears.py`. Rehearsed by `simulate_predict_ears.py`. |
| `simulate_bands.py` | How much of a band of noise can be cancelled, by delay. |
| `simulate_reference.py` | A fan's rush with a microphone next to the fan, by lead, delay and speakers. |
| `simulate_airy.py` | The recorded hums' airy noise: ceilings by delay, and a filter learned with a microphone by the noise. |
| `simulate_airy_reach.py` | The same learned filter into the Mac: recordings helped, by delay and distance. |
| `simulate_airy_ideas.py` | Ways round the delay for airy noise: a learning predictor, and only the low part. |
| `simulate_setups.py` | Steady tones with more speakers, or microphones by the ears. |
| `simulate_night.py` | Bed mode through a made-up night: rustling, turning over, a fridge, a voice, a louder hum. |
| `simulate_bed.py` | A Mac on a bedside table and a head on a pillow: shifting, rolling over, one more speaker, a volume limit. |
| `simulate_next_try.py` | Which speaker setup to try next, with levels from real runs. |
| `simulate_drift.py` | Microphones near the ears against speakers beside the head, when the Mac's microphone drifts. |
| `simulate_devices.py` | What a Bluetooth speaker, a second MacBook or phones beside the head would add as speakers. |
| `extra_speaker.py`, `live_ears_extra.py` | A third speaker on its own clock in ear mode (`--extra-speaker`): followed by two pilot tones, dropped if it stops fitting. |
| `join_check.py` | Whether another device is loud enough and its clock steady enough to join as a speaker. Plays quiet tones, or listens to them. |
| `simulate_home_hums.py` | How much quieter a home hum or a recording would sound with its tones taken down. |
| `live_ears_spots.py`, `simulate_spots.py` | Measure a few places around each ear with the head moved there (`--spots`), so high tones can follow it; and what that is worth, simulated. |
| `simulate_sweep.py` | Saving the speaker-to-ear paths at every pitch, and what that is worth. |
| `simulate_reuse.py` | A saved calibration used again, with the Mac or noise moved. |
| `by_ear.py`, `solve/by_ear_search.py` | Cancel at the ears with no phone: the listener says which setting is quieter; `scripts/by_ear.py`. |
| `user_mode/by_ear_screens.py`, `solve/by_ear_slide.py` | The same in the user app, where it asks for the phone: "Is it quieter?" once, then sliding until quietest. |
| `solve/start_guess.py`, `mac_profiles.json` | The setting to try first, by pitch and Mac model. |
| `solve/mac_measure.py`, `scripts/mac_profile.py` | What a Mac can measure of itself for a profile, and two Macs compared. |
| `user_mode/fine_tune.py` | On saved ears, "Still hear it? Fine-tune": two slides turn what is playing, and the result is kept. |
| `simulate_by_slider.py` | Sliding against answering, for a made-up listener. |
| `simulate_by_ear.py`, `replay_by_ear.py` | What a made-up listener finds that way, in made-up rooms and on ears measured in real runs. |
| `simulate_calibration.py` | That calibration and what follows, in the made-up room. |
| `first_run/` | The session above, guided and recorded, and its replay. See [first-test.md](first-test.md). |
| `practice/` | That whole run in made-up time, on a desk built from real measurements, with things going wrong. `scripts/practice_run.py`. `scripts/review_run.py` rebuilds a saved run on it and says what limited it. |
| `quiet_test/` | Measures speakers, delay and microphone gain without a noise. See [quiet-test.md](quiet-test.md). |
| `see/` | Where the listener's ears are, from the camera. `see/track.py` runs it on a video. The guided run records it, and re-aims from it with `--positions`. `see/phone_marker.py` finds the phone by the marker on its page, and `see/apart.py` runs the camera in its own process for live mode. |
| `simulate_tracking.py` | How far off those ear positions are, for people unlike the model face. |
| `simulate_following.py` | What following the ears gains when the head moves. |
| `simulate_head_distance.py` | How far the head can move from one quick measurement, and what each cheap way of following adds. |
| `simulate_reaim.py` | The same when the ears were only measured where a phone was held. |
| `simulate_finetune.py` | What a second visit to each ear, to correct the anti-tone, would gain. Not used by a session. |

## Two ideas to hold on to

- **The phone's clock is the reference.** Every phase is measured against the phone
  microphone's sample count, so readings taken at different times can be compared.
- **The speaker path** is how much quieter and later a command arrives at the microphone.
  `--mode probe` learns it per tone with a test tone. `--mode reuse` measures it once.

The reasons behind these choices are in [the decision records](adrs/).
