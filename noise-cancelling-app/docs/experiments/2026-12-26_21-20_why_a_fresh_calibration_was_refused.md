# Why a one-minute-old calibration was refused (from saved logs, written afterwards)

axel's runs `20261226-211132-376545` (`--volume 55`, reused the 16-minute-old calibration, paths 0.015 apart) and
`20261226-211220-767945` (`--volume 70`, refused it).

Between the two speaker tests the paths were 0.031 apart, well within the 0.08 allowed, but 1.63 times as large:
the volume had been turned up. The refusal was for the size (at most 1.25 times), with a message about something
having moved. The noise at the MacBook was the same (2.02 and 1.97 thousandths).

## Changed

- A common factor of up to 4 times either way is accepted: it is only the volume, and the saved paths are scaled by it.
- A refusal needs two speaker tests that both disagree, and each logs how far apart and how many times as large.

Not tried with sound.
