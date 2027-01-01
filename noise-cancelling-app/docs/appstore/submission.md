# What goes into the App Store, apart from the app

For submitting when there is a paid account ([plan](../paths/mac-app.md)). Nothing here is sent yet.

| Item | State |
| --- | --- |
| Icon, privacy manifest, usage texts, entitlements | In `mac/app/`, built into the app. |
| Privacy policy | [soundgen-phone.vercel.app/privacy.html](https://soundgen-phone.vercel.app/privacy.html), linked in the app. |
| Privacy label | Data not collected. |
| Name | "Quiet" is likely taken. A name is reserved when the account exists. |
| Screenshots, demo video | Need a real Mac with the screens seen; see [real tests](../real-tests.md). |
| Xcode project, signing | With the paid account. |

## Description (draft)

Quiet listens for the steady hum in your room, such as from a fridge, a fan or a power supply, and plays against it
through your Mac's built-in speakers so that it is quieter where you sit. How much depends on the room and the hum.
It does not remove voices, music or rushing air, and it is not for headphones.

## Notes for the reviewer (draft)

- By itself the app needs a low steady hum in the room, about 90 to 160 Hz, from something other than this Mac. In a silent
  room it says it has found none, which is right. The attached video shows it on a real hum.
- To try it: play a steady 120 Hz tone quietly on **another** computer with a speaker, across the room. A phone's
  speaker is too small for this pitch.
- The Mac cannot play the test tone itself: the app would only be turning down its own sound.
- It uses only the built-in speakers, turns the volume down to 70 % and never up.
- The camera and the phone are optional and off until chosen.
