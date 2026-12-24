"""What was measured on the desk on 2026-12-24, around the steady hum just under 100 Hz.

A path is what a microphone heard of one speaker per unit of command, as `solve/ear_aim.py` gives it:
(size, angle in degrees) for the left and right speaker. An ear's noise is its size and angle against
the noise at the MacBook microphone. Only derived numbers are here; the recordings stay private.
"""

from __future__ import annotations

HUM_HZ = 99.92
HUM_AT_MAC = 3.8e-4  # amplitude at the MacBook microphone
LOOP_DELAY_SEC = 0.192  # speakers to microphone, see the delay and stalls note
PHONE_CLOCK_RAD_S = -0.009  # the phone's clock against the Mac's, at 100 Hz

# MacBook microphone, by the Mac's volume. 40 and 75: the 22:36 run. 100: the 22:05 run.
MAC_PATHS = {
    40: ((0.0332, -118.0), (0.0257, -128.0)),
    75: ((0.1161, -105.0), (0.0885, -112.0)),
    100: ((0.2017, -100.0), (0.1500, -108.0)),
}

# The ears as the 22:36 run read them, by volume. They grew far less with the volume than the MacBook
# microphone did. The second reading at 75 is the retried left hold: the app called it 12 dB too quiet.
EARS_TONIGHT = {
    "left": {40: ((0.0056, 131.0), (0.0105, 118.0)), 75: ((0.0143, 49.0), (0.0135, 76.0)),
             100: ((0.0340, 102.0), (0.0520, 137.0))},
    "right": {40: ((0.0081, 115.0), (0.0028, 53.0)), 75: ((0.0143, 115.0), (0.0075, 80.0)),
              100: ((0.0340, 102.0), (0.0520, 137.0))},
}
LEFT_RETRY = ((0.0065, 24.0), (0.0010, 27.0))
EAR_NOISE = {"left": (1.59, 72.0), "right": (1.62, 73.0)}

# Ears that hear the speakers about a quarter as strongly as the MacBook microphone does, at every volume:
# the 800 Hz run's hum readings, and what a run needs to get as far as cancelling.
EAR_SHARE = 0.25
EAR_ANGLE = {"left": (20.0, -25.0), "right": (-30.0, 15.0)}  # against the MacBook microphone's
