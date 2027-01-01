# The native Mac app, for the Mac App Store

axel asked for a native Mac app for users (2026-12-31), to be released on the Mac App Store eventually. **Nothing is
built yet:** building starts when the optimizing axel asked for first has landed. There is no paid Apple Developer
account yet (axel, the same day). Apple's rules below were read on 2026-12-31: read them again before submitting.

## Decisions

| Question | Plan |
| --- | --- |
| Python inside, or native? | **All native Swift.** Python stays as the lab: simulations, rehearsals and the reference the Swift code is compared with. |
| Who plays and records? | One small C library on Core Audio, used by the app and by the Python scripts. |
| First version to build | Always-on and its sliders, as the first milestone. |
| First store release | **The phone, as an optional step, and the camera to go quiet when you leave.** Following the ears for high hums is an option (axel, 2027-01-01). See [below](#phone-and-camera). |
| Who is it for first? | axel's own MacBooks, sandboxed from the first build, so nothing has to be undone for the store. |

### Why native

Python in a Mac App Store app is possible but costly. Every binary inside must be signed to inherit the sandbox
([Apple](https://developer.apple.com/forums/thread/706390)), App Review has
[rejected apps over one string in Python's standard library](https://github.com/python/cpython/issues/120522), no
code may be downloaded to add features (guideline 2.5.2), and the bundle would carry an interpreter, numpy and scipy
for about 2,200 lines of always-on code. Porting those lines is small work, and it starts after the optimizing, when
they have settled.

The price is two copies of the hum logic. To keep them alike, the Swift code is run on the same recorded and made-up
microphone input as Python and must give the same commands. Changes are made in Python first until the app is the
main way in.

## What the user sees

1. Opens **Quiet** (a working name). One line says what it does: low, steady hums, on the Mac's own speakers.
2. macOS asks for the microphone: "Sound is used on this Mac only. Nothing is recorded or uploaded." If refused, a
   button opens the Microphone page in System Settings.
3. **Listening.** "A new hum takes about 20 seconds."
4. It finds one: "You will hear the hum swell and dip" while each speaker is tried.
5. It plays softly and asks **Is it quieter?** Yes plays it at full strength. No tries something else.
6. Done. A menu bar icon shows the state, with On/Off, Sliders and Quit. The setting is kept, so the next start is
   faster. Starting at login is offered, and off until chosen (2.4.5(iii)). Quit stops everything.

Said plainly when true: there is no hum it can help with ("I can't help with rushing air, voices or music"), or
headphones or another output are selected. No decibel figure: nothing measures the ears.

## The pieces

- **Audio library** (C): one duplex stream, a tone bank that changes pitch without phase jumps, a microphone ring
  buffer, every reading and command stamped in one sample clock, dropped or late audio reported, and the volume
  ceiling and a hard stop inside the callback. No filter in the callback yet: the fridge and fan noise work has not
  started a low-delay path, and in simulation [less delay barely helps tone
  following](../experiments/2026-12-27_17-54_would_a_faster_sound_path_help_wandering_hums.md).
- **Hum logic** (Swift, with Accelerate for the maths): a port of `always_on/` and what it uses from `listen/` and
  `solve/start_guess.py`. No numpy, scipy or PortAudio in the app.
- **App** (SwiftUI): window, menu bar icon, permission, sliders, saved settings in the app's container.
- Built-in speakers and microphone are found by type, not by the name "MacBook Pro", so a MacBook Air works.

## What the Mac App Store asks

| Rule | For us |
| --- | --- |
| Sandbox (2.4.5(i)), one self-contained bundle, built with Xcode (ii) | An Xcode project. Entitlements: app sandbox, `com.apple.security.device.audio-input`. No `osascript`, no Homebrew tools. |
| Microphone (2.5.14, 5.1.1) | `NSMicrophoneUsageDescription` that says what the sound is for, and the window shows when it is listening. |
| Privacy (5.1.1(i)) | A privacy policy page, linked in the app and the store listing. No sound or picture is sent to us, so aim for "data not collected". |
| Accuracy and naming (5.2) | No claim of a measured reduction. Check the name is free. |
| Review | The reviewer has no hum at hand: send notes and a short video ([drafts](../appstore/submission.md)). A hum the app plays itself would not work: it would only turn down its own sound. |
| Account | A paid [Apple Developer Program](https://developer.apple.com/programs/) membership, needed only to submit. |

**Volume safety in the sandbox works on a virtual Mac.** On GitHub's Mac (2026-12-31,
[run](https://github.com/lurifaxel/soundgen/actions/runs/53028829072)) the sandboxed app lowered the output volume
from 100 to 70 with Core Audio, joined microphone and speakers into one device and ran. On a real MacBook Pro the app passed its unattended check the same
day ([note](../experiments/2026-12-31_20-32_one_sitting_of_real_tests.md)). The app refuses to play where it cannot lower the volume, or where the
output is not the built-in speakers, and the ceiling in the library stays whatever happens.

The app is built with [a script](../../mac/build_app.sh), which needs no Xcode. An Xcode project is added when
there is a paid account to submit with.

## Phone and camera

Both are in the first store release (axel, 2026-12-31: "Yes both"). The phone has the strongest measured results:
the ears are measured with it. It is an optional "make it better" step after always-on, which needs neither. The
camera goes quiet when the chair is empty. For hums above 200 Hz it can also follow the ears (axel, 2027-01-01, as an
option): after a second measurement, with the phone at each ear in five head positions, the speakers are aimed by
where the camera sees the head (`QuietCore/Follow.swift`,
[made-up check](../experiments/2027-01-01_09-04_the_app_follows_your_ears_for_high_hums.md)). At lower pitches a fixed aim
[keeps 6 dB to about 25 cm](../experiments/2026-12-26_21-20_how_far_the_head_can_move.md), so nothing is followed.
The head's place comes from MediaPipe's face model run by Core ML, with Vision's face box to find the face
([compared](../experiments/2027-01-01_13-33_face_box_vision_points_and_mediapipe_on_drawn_video.md)).

### The phone, with no certificate warning

| Way | Gets | State |
| --- | --- | --- |
| 1. The page hosted on Vercel, connected straight to the Mac over WebRTC ([ADR 0010](../adrs/0010-hosted-phone-page.md)) | Any phone, Android too | Live for the Python tools; to be tried on a real phone |
| 2. iPhone as the Mac's microphone ([Continuity Camera](https://support.apple.com/en-us/102546)), later | No page or server. iPhone XR or newer, same Apple Account | Built for the Python tools (`--phone-mic iPhone`), rehearsed on a made-up iPhone, not tried on a real one |

The hosted page is built first: it also covers Android, and axel's iPhone is old, so way 2 cannot be tried on real
hardware for now (axel, 2026-12-31: "Old iphone."). The app takes the phone's measurements through one interface,
so that way 2 is easy to add.

Before way 2 is added, `scripts/iphone_mic_check.py` (or `iPhoneCheck.command`) answers with pass or fail in about
4 minutes on an iPhone XR or newer, see [the runbook](../runbook.md#the-iphone-as-the-macs-microphone):

- whether the iPhone filters low hums before sending (macOS's mic modes apply only to
  [Apple's voice-processing unit](https://developer.apple.com/videos/play/wwdc2021/10047/), which we would not use);
- whether it stays connected held at an ear (Apple describes it mounted and still);
- whether its own clock can be made up for with the Mac's microphone as reference.

A sandboxed app should be able to pick it, under the same microphone permission
([Apple's sample](https://developer.apple.com/documentation/avfoundation/supporting-continuity-camera-in-your-macos-app)).
Not tried in a sandbox.

In the app, way 1 needs:

- no WebRTC library: WebKit's own is used, in a web view that is never shown ([tried](../adrs/0010-hosted-phone-page.md));
- the entitlements `com.apple.security.network.client` and `.server`, and `NSLocalNetworkUsageDescription`, as
  [sending on the local network asks the user once](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy);
- a privacy policy that says the site passes sealed pairing notes and never sound;
- the site staying up, as part of the product.

Not planned: the USB cable and `adb` cannot be used from the sandbox, an iPhone app of our own would be a second
thing to build and review, and a certificate per install is not needed while the hosted page works.

### The camera in the sandbox

It uses Apple's Vision framework, as mediapipe's and opencv's Python packages bring
[FFmpeg under the LGPL](https://pypi.org/project/opencv-contrib-python). It needs `com.apple.security.device.camera`
and `NSCameraUsageDescription`. Vision finds other face points than mediapipe, so our pose fit has to be matched to
them. Compared on drawn video, MediaPipe follows far better than Vision's box or points
([note](../experiments/2027-01-01_13-33_face_box_vision_points_and_mediapipe_on_drawn_video.md)).  The camera finds the phone by the marker on its page; it cannot yet find an iPhone held at your ear in way 2.

How accurate it is gets settled before head following starts:

- **Drawn video** (`see/render.py`, on a Mac or a GitHub macOS runner): exact positions, to compare with mediapipe's
  [2.4 cm median](../experiments/2026-12-23_05-30_ear_tracking_drawn_video.md). It says little about real faces.
- **A real face:** no footage with known positions exists yet. Run the
  [ruler check](../experiments/2026-12-23_07-35_ruler_check.md) once with `--save-video` (about 5 minutes, no sound),
  then both trackers on that video. It can go in the same sitting as the phone checks.

## Licences

- **Code:** our own code and Apple's frameworks.
- **Face model:** MediaPipe's, Apache 2.0, its notice in the app (`mac/app/FaceMesh.LICENSE.txt`).
- **Sounds:** the app needs no recording. For the demo hum, make a tone, or take one from `sounds/`, whose
  recordings are all CC0.
- **The collection in the project files is not cleared for shipping.** Its index lists 4 freesound files with the
  licence still to check, and among the home hums 43 are CC BY (credit needed) and 14 "CC0 or CC BY (check the
  page)".

## Signing

- Now: build on the Mac itself, signed with the same certificate every time, such as a free "Apple Development" one.
  With ad-hoc signing [macOS asks for permissions again after each build](https://developer.apple.com/forums/thread/819406).
- Later, with the paid account: the same Xcode project, signed for the store and uploaded. Developer ID and
  notarization are only needed for giving it out outside the store.

## Testing without axel

| Level | What it shows | Needs |
| --- | --- | --- |
| Swift against Python on the same input, many rooms from the simulator | The port does what the tested code does | A Swift compiler |
| Audio library with a made-up device | Gliding, time stamps, ceiling | A Mac or CI |
| A GitHub macOS runner builds the sandboxed app and runs the silent checks | It compiles from a clean checkout | A workflow |
| Silent run of the signed app on the Mac: permission, volume read, entitlements | The sandbox allows what we need | axel's Mac, no sound |
| App started unattended with the other Mac playing a hum, pass or fail from its report | It works on the real Macs | Both Macs, when the hardware is back |

Only then: axel opens it, answers the permission question, and says whether it got quieter.

## Order of building

1. Empty sandboxed app: asks for the microphone, reads and lowers the volume. Settles the unchecked point.
2. Audio library.
3. Port the hum logic, compared with Python. This can run beside 2 and 4.
4. Screens, menu bar icon, sliders.
5. Silent checks, then the unattended run on the Macs.
6. Phone, and the camera that sees you leave, both before the store release.
7. Before submitting: privacy page, name, review notes.

## What it will not do yet

By itself always-on only plays against hums from 90 to 160 Hz; from 50 to 1000 Hz it plays where asked to try or
where a setting was kept. It is
[not yet shown that a person at the computer hears less noise](../../README.md#status). That matters more for a store
app than any rule above: the app makes the current result easy to use, it does not make it stronger.
