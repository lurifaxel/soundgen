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
limit in the sandbox and the delay the device reports are all untested. The sliders were not ported at
that point (see below).

## Later the same day: the sliders and saved settings

Two more scenarios: the sliders and then a new start with what was kept, and a try at one speaker at a time. The
first run differed (89 places): the Swift first strength slide went the whole way, where `tune.py` gives 4 times to
either side. Fixed; all six scenarios are then the same (149 and 75 entries for the new two).

## Later: stalls that say how long they were

The Python change that turns each path by how much later the speakers are after a stall (main at da1d9c8) was
ported, with a seventh scenario of three such stalls. Both behave the same (193 entries, 48 path updates). The app
now also keeps the large sound buffer from the start.

