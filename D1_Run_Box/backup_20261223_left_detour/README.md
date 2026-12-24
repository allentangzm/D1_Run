# Day 6 · Earlier left-detour version

This directory preserves the two files from the December 23 backup. Its `Two` route corresponds to `TwoLeft` in the [revised program](../README.md). The six recorded runs belong to the parent directory. No records for a two-box left detour were found in that series.

**Historical source only. Do not deploy it.** The early field note predates the trials. It described AI-assisted software based on the 14 Day 5 runs, tested with a mock robot. It warned that front protection was off, the robot could continue despite people or boxes in the path, and remote stopping required Wi-Fi. It assumed no independent emergency stop. An observer monitored the robot throughout.

## Schedule and setup

The note proposed alternating P61, P63 and P65 with one box and P62, P64 and P66 with two, starting at P61. The saved program actually lists the three one-box IDs first. The [later records](../runs/results.csv) show the block order and the change to the middle route for the two-box trials.

- The Mac and robot used a common Wi-Fi network, with SSH handling login directly. Private identifiers have been removed.
- The long dimension of each box ran forward. The near-edge midpoints were measured from E before each trial. For one box the 35 × 23 cm footprint started 102.5 cm forward and 20 cm left at its near-edge midpoint. For two boxes the larger midpoint was 62.5 cm forward and 60 cm left. The 29.5 × 22 cm box had its midpoint 145.25 cm forward and 20 cm right.
- The prone robot faced H with its nose above the lower edge of E. A rightward heading error reduced clearance. The notes described clearing 3 m ahead and either 1.7 m or 2.4 m to the left for the single-box and two-box routes respectively, with observers over 1 m to the right of E–H. These historical dimensions provide no safety assurance.
- A recording covered the start, boxes and finish. The launcher selected the next slot and showed control checks before requesting confirmation. During the final 30-second standing hold, the intended measurement was the center of the body projected onto the floor. Lying down could change the measurement.
- The operator recorded contact, forward and left displacement and notes. Enter during motion, Ctrl-C, window closure or the separate stop launcher requested a stop. The notes estimated eight seconds to lie down if the request arrived. During disconnection, the robot could finish the route before lying down.

## Route definitions and calculations

Both routes ended with the measurement hold. Both used the target 240 cm forward and 40 cm left. Neither route applied a measured stride correction.

| ID group | Route | Sequence |
|---|---|---|
| P61, P63, P65 | One | Left 45°, 1.1314 m, right 45°, 1.2 m, right 45°, 0.5657 m |
| P62, P64, P66 | Two | Left 75°, 1.2423 m, right 75°, 1.2785 m, right 45°, 1.1314 m |

The December 22 redesign increased two-box travel from 313.14 cm to 365.22 cm. The old path had 15 contacts in 20 simulations. This revision went left of both boxes. It was later retained as one of two options.

The figures below are estimates from the original backup. They used Day 2 and 3 errors and a 60 × 45 cm body envelope with an allowance for leg swing. The 75° error was inferred from 45° data. They are distinct from the subsequent planning estimates in the revised notes.

| Assumption | One box | Two boxes |
|---|---:|---:|
| Aligned clearance | About 36 cm | About 36 cm |
| Clearance with 5° right error | About 22 cm | About 26 cm |
| Clearance with 10° right error | About 9 cm | About 17 cm |
| Forward endpoint when aligned | 237–256 cm | 226–254 cm |
| Left endpoint when aligned | 33–77 cm | 28–101 cm |

## Recording rules

Each condition called for three repeats with a fixed route, placement and starting pose. The protocol excluded longer paths and kept the 21:40 S02 trial with the 15 cm rightward shift separate. A stopped run retained its ID. A failed stand did not count, and a retry could not overwrite an original result.

The original interface offered `list`, `show P62`, a remote status check and a host override. Its summary format used one row per attempt and separate folders for forms, event logs and telemetry. The independent measurement columns were `x_forward_cm` and `y_left_cm`. The onboard `robot_est_*` fields were excluded from independent scoring. Use the parent study for the actual records and the revised route definitions.
