# Experiment: reuse a saved calibration, simulated

## Status
- `complete`
- Start time: 2026-12-24 23:30 UTC. Simulation only.

## Purpose
Milestone 6: skip the ear holds after a restart. How far can the Mac or the noise move before a saved
calibration is more than 3 dB worse than a fresh one, and can the Mac's own microphone tell?

## Hypothesis
The speaker test at the Mac's microphone corrects for a changed delay and volume, so an unmoved desk
reuses within 3 dB. It does not notice the Mac having moved, which costs over 3 dB within a few centimetres.

## Control
Rooms of `simulate_ears`, one tone, readings off by 2%, the delay different after the restart.

## Variable
How far the Mac (speakers and microphone together) or the noise source has moved.

## Primary Metric
dB short of a fresh calibration in the same place, median room, both ears together.

## Result
`python -m noise_cancelling.simulate_reuse`, 100 rooms per row. `short` is how far the saved calibration is
behind a fresh one (median dB, both ears), `over 3 dB` the share of rooms further behind than that,
`test flags` the share the speaker test warns about (10%), `check flags` the share the ear check rejects,
`caught` the share rejected among rooms over 3 dB short.

```
   Hz  moved   cm  saved dB  fresh dB  short  over 3 dB  test flags  check flags  caught
  100    Mac    0      15.3      16.0    0.0         9%          0%           6%     11%
  100    Mac    1      15.4      15.8    0.0        13%          0%           7%      8%
  100    Mac    2      14.7      15.4    0.1        15%          0%          10%     27%
  100    Mac    5      12.8      14.7    0.3        28%          0%          19%     43%
  100    Mac   10      10.2      14.5    1.1        38%          0%          30%     61%
  100    Mac   30       4.2      11.8    4.3        57%         21%          60%     84%
  100  noise    0      15.3      16.0    0.0         9%          0%           6%     11%
  100  noise    1      14.8      15.7    0.0        13%          0%           7%     15%
  100  noise    2      13.7      15.4    0.1        16%          0%          10%     31%
  100  noise    5      11.2      15.2    0.5        32%          0%          22%     50%
  100  noise   10       8.1      14.6    1.2        42%          0%          36%     71%
  100  noise   30       5.2      13.2    3.0        50%          0%          50%     82%
  200    Mac    0      20.2      23.3    0.3        28%          0%          10%     18%
  200    Mac    1      18.2      23.2    1.5        38%          0%          13%     21%
  200    Mac    2      17.2      23.2    3.1        50%          0%          20%     30%
  200    Mac    5      13.0      23.4    7.5        71%          0%          44%     55%
  200    Mac   10       8.7      23.2   12.4        83%          9%          78%     84%
  200    Mac   30       1.7      19.5   18.4        93%         56%          98%    100%
  200  noise    0      20.2      23.3    0.3        28%          0%          10%     18%
  200  noise    1      18.7      23.3    1.4        38%          0%          15%     24%
  200  noise    2      16.7      23.2    2.9        48%          0%          24%     33%
  200  noise    5      13.0      23.1    7.8        67%          0%          43%     58%
  200  noise   10       9.2      22.8   12.6        78%          0%          67%     77%
  200  noise   30       1.7      23.9   19.3        96%          0%          94%     96%
  300    Mac    0      20.4      24.3    0.1        25%          0%           5%      4%
  300    Mac    1      17.2      24.0    1.1        45%          0%          13%     16%
  300    Mac    2      12.9      23.4    3.8        54%          1%          34%     50%
  300    Mac    5       7.8      21.2    9.4        66%         10%          71%     85%
  300    Mac   10       3.9      20.1   14.6        79%         43%          87%     92%
  300    Mac   30      -1.6      20.3   22.3        95%         88%          98%     98%
  300  noise    0      20.4      24.3    0.1        25%          0%           5%      4%
  300  noise    1      17.8      24.7    0.9        39%          0%          14%     21%
  300  noise    2      14.4      24.2    4.0        53%          0%          30%     45%
  300  noise    5       9.4      23.3    9.7        68%          0%          64%     85%
  300  noise   10       5.2      22.8   15.2        83%          0%          81%     92%
  300  noise   30      -0.9      20.7   21.0        95%          0%          97%     98%
  500    Mac    0      22.0      25.8    0.1        21%          0%           9%      0%
  500    Mac    1      16.8      24.7    3.5        53%          0%          22%     26%
  500    Mac    2      11.8      25.4    7.0        63%          2%          49%     60%
  500    Mac    5       6.3      23.5   14.1        82%         28%          85%     90%
  500    Mac   10       1.5      22.8   20.4        92%         63%          95%     97%
  500    Mac   30      -3.2      21.8   25.5        95%         83%          99%     99%
  500  noise    0      22.0      25.8    0.1        21%          0%           9%      0%
  500  noise    1      14.0      25.6    4.1        52%          0%          41%     48%
  500  noise    2      10.7      26.1    8.7        60%          0%          56%     70%
  500  noise    5       6.4      24.2   15.7        74%          0%          78%     88%
  500  noise   10       1.9      26.6   22.3        86%          0%          87%     90%
  500  noise   30      -2.6      23.9   26.0        98%          0%          97%     98%
```

## Conclusion
- Partly as expected. Unmoved, the median room loses at most 0.3 dB, inside the 3 dB pass mark, but 9 to 28%
  of rooms still miss it, from reading errors alone at these deep reductions.
- The Mac or the noise may move about 1 cm at 200 to 500 Hz before the median room fails the pass mark, and 10
  to 30 cm at 100 Hz. Carrying the Mac to another room, or to another spot on the desk, means new holds.
- The speaker test does not work as the check: it never sees the noise move, and sees the Mac move only past
  5 to 10 cm. The check has to be the phone at each ear with cancelling on.
- The ear check rejects an unmoved desk in 5 to 9% of rooms and catches most large moves, but only about half
  of the 2 cm ones. It is judged as: under 20 dB minus 6 dB (or minus 6 dB from what was saved, if less).
- Built as `first_run.py --reuse last` (off unless given). The rehearsal passes with 1 and 4 positions.

## Not covered
- The head is assumed to be where it was. Sitting 2 cm off costs as much as moving the Mac 2 cm. With 4
  positions the camera measures moves from where you sit at the new speaker test, so a different seat shifts
  every saved position.
- The lid angle and the reflections off the screen are not simulated. Closing and reopening the lid to another
  angle also changes where the camera thinks you are.
- Reusing the speaker-to-ear paths for a new noise saves no holds here: the new noise still has to be heard at
  each ear.
