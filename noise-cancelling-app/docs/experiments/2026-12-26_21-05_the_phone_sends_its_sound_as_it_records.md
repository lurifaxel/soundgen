# The phone's sound as it arrives, for the ear measurement (no sound played)

Took the phone page's streaming from `claude/fast-loop` (page, server, `Phone.stream`), not its player changes.
The ear measurement now takes its 2.4 s from the stream, and records and uploads as before if the phone does not
stream or a block is lost.

Checked here with the real server and a made-up phone posting 20 ms blocks: 2.4 s of samples, in order, in 2.8 s
including the start. Not tried with a phone. Expected to save the 0.5 s upload per ear.

Needs `web_phone.py --restart` and a reload of the phone page.
