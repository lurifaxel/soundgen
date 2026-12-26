# Where the 11 seconds per ear go (from saved logs, written afterwards)

No new sound: `events.jsonl` of runs `20261226-204334-928948` and `20261226-204620-999440`.

| step, per ear | about |
|---|---|
| speech ("got it", "phone at your right ear"), moving the phone, camera sees it 0.7 s | 5 s |
| read the silent level | 0.9 s |
| record 2.4 s and upload | 3.0 s |
| on/off check: 0.6 s wait, off reading, on reading | 2.3 s |

## Changed

- Nothing is spoken (PR 216); the camera needs 0.4 s instead of 0.7 s.
- The silent level is read once, after the turns, and is also the check's "off". This drops one reading and the
  0.6 s wait.

About 4.6 s of machine time per ear stays, plus the move. Not tried with sound yet.

## Next

Getting under this needs the phone to stream raw audio while it records, so that one recording holds the turns
and the check. Shortening the 2.4 s recording could not be tried on saved audio: the switch times are not saved.
