# Does the Swift port of always-on do what the Python does?

Simulated, no hardware. Written afterwards, from the run of `mac/parity.py`.

## Setup

Python (`always_on/live.py`) and Swift (`mac/Sources/QuietCore`) each ran the four scenarios of
`mac/parity_scenarios.json` on the made-up Mac, with the same made-up noise. Compared: every line said and every
history entry, numbers to 1 part in 10 000. Code: main at 0d8a6b5 plus the new `mac/`. Swift 6.0 on Linux.

## Result

| Scenario | Entries | Differences |
| --- | --- | --- |
| two hums, a dead spot, keys, other sound, the Mac moved | 183 | none |
| one hum that drifts and stops | 129 | none |
| worse, again and again | 162 | none |
| a stall, then a louder hum | 120 | none |

Python also logs what a stall looked like to the sound system (`slip`), which the Swift core does not keep. The
comparison leaves that field out.

## What it means

The port behaves as the Python in these cases. It says nothing about sound on a real Mac: Core Audio, the volume
limit in the sandbox and the delay the device reports are all untested. The sliders and saved settings are not
ported, so no scenario covers them.
