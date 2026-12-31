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
| Phone and camera | **Open** (axel asked, 2026-12-31). Proposed: both in before the store release. See [below](#phone-and-camera-open). |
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
| Privacy (5.1.1(i)) | A privacy policy page, linked in the app and the store listing. Nothing leaves the Mac, so "data not collected". |
| Accuracy and naming (5.2) | No claim of a measured reduction. Check the name is free. |
| Review | The reviewer has no hum at hand: send notes, a short video, and a demo hum the app can play for itself. |
| Account | A paid [Apple Developer Program](https://developer.apple.com/programs/) membership, needed only to submit. |

**Volume safety in the sandbox is unchecked.** The plan is to read and lower the output volume with Core Audio. If a
sandboxed app cannot, the app must refuse to play on a loud Mac rather than go on, and the ceiling in the library
stays whatever happens. This is the first thing to try.

## Phone and camera (open)

The phone is what has measured results: the ears are measured with it, and cancelling from that is the strongest
thing built so far. Always-on needs neither, which is why it comes first in the order of building, not because the
others matter less. The camera by itself cancels nothing more: it follows the head from places the phone measured
([one measured place is not enough](ear-tracking.md#with-only-a-phone-measurement-one-position-is-not-enough)), and
it can go quiet when the chair is empty.

**Proposed:** the first store release has the phone as an optional "make it better" step, and the camera if Vision is
accurate enough. Not decided by axel.

### The phone without a certificate warning

The warning comes from the phone's browser: its microphone needs HTTPS, and the Mac signs its own certificate. A Mac
app cannot switch the warning off. Ways round it, in the order to try:

| Way | Gets | Needs, and unknowns |
| --- | --- | --- |
| 1. iPhone as the Mac's microphone ([Continuity Camera](https://support.apple.com/en-us/102546)) | No page, no server, no certificate | iPhone XR or newer on iOS 16, same Apple Account, Bluetooth and Wi-Fi or a cable. Three unknowns below. |
| 2. Our own iPhone app | No warning, works with any Apple Account | A second app to build and review. |
| 3. A real certificate per install, as Plex does ([ADR 0009](../adrs/0009-user-mode.md)) | The web page without a warning, Android too | A domain and a small service. Some routers block it. |

Way 4 is built for the Python tools: the page hosted on Vercel, connected straight to the Mac over WebRTC
([ADR 0010](../adrs/0010-hosted-phone-page.md)). Any phone, no warning; in the app it would need a WebRTC library.

About way 1:

- **A sandboxed app should be able to pick it.** It appears to apps as one more microphone
  ([Apple's sample](https://developer.apple.com/documentation/avfoundation/supporting-continuity-camera-in-your-macos-app)),
  under the same microphone permission. Not tried in a sandbox.
- **macOS's voice filtering should not touch it.** Mic modes apply only to apps using Apple's voice-processing unit
  ([WWDC21](https://developer.apple.com/videos/play/wwdc2021/10047/)), which we would not use.
- **Unknown: does the iPhone filter low hums before sending?** Nothing from Apple found either way. Test: play a 90
  to 160 Hz hum, record it with the iPhone and the Mac's microphone at once.
- **Unknown: does it stay connected held at an ear?** Apple describes it mounted, locked and still.
- **Unknown: timing.** The iPhone has its own clock. Recording the Mac's microphone at the same time as a reference
  should take care of that; not tried.

The first two need the hardware back: a few minutes with the iPhone and one MacBook. For way 1 the Python app can
now use the iPhone (`--phone-mic iPhone`), and `scripts/iphone_mic_check.py` answers the unknowns with pass or
fail; see [the runbook](../runbook.md#the-iphone-as-the-macs-microphone).

### The camera in the sandbox

It would use Apple's Vision framework, as mediapipe's and opencv's Python packages bring
[FFmpeg under the LGPL](https://pypi.org/project/opencv-contrib-python). Vision finds other face points than
mediapipe, so our pose fit has to be matched to them.

Can its accuracy be tested on what we have? Only in part:

- **Drawn video** (`see/render.py`): positions are exact, so it compares with mediapipe's
  [2.4 cm median](../experiments/2026-12-23_05-30_ear_tracking_drawn_video.md). Vision runs only on a Mac, which a
  GitHub runner can be. It says little about real faces.
- **Real footage with known positions: none.** The
  [first ruler run](../experiments/2026-12-23_07-35_ruler_check.md) kept face points but no video, and the
  [one screen recording](../experiments/2026-12-24_10-41_camera_check_on_mac.md) on axel's Mac has no true positions.
- **To settle it:** run the ruler check once with `--save-video` (about 5 minutes, no sound), then run both trackers
  on that video.

### Whatever the phone way

The USB cable and `adb` route cannot be used from the sandbox. A web page served by the app needs
`com.apple.security.network.server`; accepting incoming connections needs
[no Local Network permission](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy).

## Licences

- **Code:** the app would ship only our own code and Apple's frameworks. A phone page may need a certificate library;
  check its licence then.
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
6. Phone and camera (open, above). Before submitting: privacy page, name, review notes.

## What it will not do yet

Always-on only plays against hums from 90 to 160 Hz, and it is
[not yet shown that a person at the computer hears less noise](../../README.md#status). That matters more for a store
app than any rule above: the app makes the current result easy to use, it does not make it stronger.
