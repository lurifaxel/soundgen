# Experiment: rehearsal of the live app (simulated)

## Status
- `done`

## Purpose
See whether one command on a clean checkout catches the faults that have so far only shown up on the real Macs.

## Run Command
`python -m pytest tests/rehearsal.py -n 4`, on a Linux container, no hardware and no sound.

## Results
- All four scenarios pass in 62 s.
- Each of six faults put in on purpose made it fail: a camera function that does not exist, a camera process
  that crashes at the start, a lost recording that ends the run, a stopped noise that goes unnoticed, a bad
  short hold taken as it is, and a second `web_phone.py` that takes over.
- Seen on the way: if the camera's watching thread raises, the app does not say so. It goes on asking for the
  phone to be shown ("still waiting"). The rehearsal catches it by timing out.

## Conclusion
It covers the faults it was made for. It says nothing about the real speakers, room, phone or face.

## Next Step
Run it before merging a change to a live mode. Report a dead camera thread in `see/apart.py`.
