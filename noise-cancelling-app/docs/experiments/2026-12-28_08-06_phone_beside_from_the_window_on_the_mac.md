# The phone beside the head from the Quiet window, on the Mac

Written afterwards from the other thread's run files and window log (3 runs at 120 Hz, the window hidden and its
buttons pressed through its code).

**Result.** Every step up to "It's there" worked 3 of 3. Run 3: 8.6 dB quieter at the phone, 8.9 after off and on,
against 1.5 dB louder with always-on alone. Runs 1 and 2 had to listen first; the sound side then cancelled, but the
window stayed on "Keep it quiet" with no button. The break after "It's there" was 30, 42 and 22 s.

**Cause and fix.** After listening the sound side says "Cancelling, aimed beside your head", not "now: cancelling",
and only the latter was shown. Both are now. The window also adds "Turn off" to any screen with sound that lacks one.
The listening path is now rehearsed (`tests/test_user_mode.py -k beside`), on the fake desk.
