# Day 6 · D1 box trials P61–P66

[All six records](runs/results.csv) · [Earlier left-detour version](backup_20261223_left_detour/README.md) · [Day 5 and archive overview](../README.md)

The field team ran the three single-box trials first, followed by three two-box trials. All six controller logs report completion. The six current forms record no contact, including later updates. P65 originally had a blank contact field and was confirmed retrospectively. Contact reports and onboard endpoint estimates are distinct from independent video measurements.

| Order | Layout | Recorded route | Trial IDs | Completion |
|---|---|---|---|---:|
| First block | B · one box | One | P61, P63, P65 | 3/3 |
| Second block | C · two boxes | TwoMiddle | P62, P64, P66 | 3/3 |

**Historical source only. Do not deploy it.** Front protection was disabled. The robot followed fixed commands and could continue toward a person or box. The field notes assumed no reliable independent emergency stop. Remote stopping depended on network availability. These trials did not test V6 on hardware.

## Two-box routes

The revised program offered two paths through the same layout. The first two-box trial required a choice. On later trials Enter retained the previous route. The program warned about changes because trials on different routes must be analyzed separately.

| Choice | Route | Reason considered | Main limitation |
|---|---|---|---|
| 1 | TwoMiddle | Passes between the boxes. The model suggested a tighter endpoint cluster. | The original setup calculation estimated a 7–8% contact fraction with placement errors. |
| 2 | TwoLeft | Passes left of both boxes. The notes estimated about 40 cm of clearance. | Longer, more endpoint spread and a larger area required on the left. No physical trial in this series used it. |

![Two modeled routes in Layout C](two_box_routes.png)

The path sketch uses a body envelope and measured step-length assumptions. The dashed line shows the earlier plan from the same starting position. L and R denote left and right of E in centimeters. The blue region is a model of the swept body area. It is not measured foot clearance.

## Setup and measurement

The local coordinates use E as the reference, with forward positive along the E–H line and left positive across it. The long side of each box lay parallel to the forward axis. The team remeasured the midpoint of the edge nearest E for each trial.

| Layout | Box size, length × width × height (cm) | Near edge midpoint, forward and left (cm) | Center, forward and left (cm) |
|---|---|---|---|
| B | Large, 35 × 23 × 12.5 | (102.5, 20) | (120, 20) |
| C | Large, 35 × 23 × 12.5 | (62.5, 60) | (80, 60) |
| C | Small, 29.5 × 22 × 11.2 | (145.25, −20) | (160, −20) |

1. The Mac and D1 shared a Wi-Fi network. SSH handled login directly. The launcher did not capture or store the password. The host and account identifiers are redacted here.
2. In B the small box was absent. The prone robot had its nose over the lower edge of E and faced H. A rightward heading error reduced clearance on the single-box and left-detour plans.
3. For the middle route, the setup sheet allowed a difference of up to 3 cm between head and tail distances from the E–H line, approximately 3° under the assumed geometry. Either direction of error could cause contact, especially a rightward heading error.
4. The historical field sheet described clearing 3 m forward and 1.7 m left of E, or 2.4 m left for TwoLeft, apart from the boxes. The observer stood more than 1 m to the right of the E–H line. These dimensions describe the past setup only.
5. The camera covered the start, boxes and finish. The operator selected the route, reviewed the checks and confirmed the trial. A floor mark below the center of the body during the 30-second standing hold was intended to capture the endpoint before the robot shifted while lying down.
6. The form required a contact response. Forward and left endpoint measurements and notes could be left blank. The review uses the exact archived fields.

Enter during motion, Ctrl-C, closing the terminal and the stop launcher requested a stop. The operator watched for potential contact. The old estimate of eight seconds to lie down depended on receiving the request. The robot could continue during a network outage.

## Route definitions

The target was 240 cm forward and 40 cm left. The sequences below omit intermediate pauses. Exact commands and pauses are recorded in each form.

| Route | Nominal sequence | Commanded travel |
|---|---|---:|
| One | Left 45°, 1.1314 m, right 45°, 1.2 m, right 45°, 0.5657 m | 289.71 cm |
| TwoMiddle | 1.12 m, left 35°, 0.70 m, right 40°, 0.65 m | 247.00 cm |
| TwoLeft | Left 75°, 1.2423 m, right 75°, 1.2785 m, right 45°, 1.1314 m | 365.22 cm |

The One and TwoLeft lengths did not include measured stride corrections. The middle route used walking and turning errors measured on Days 2 and 3. All three recorded TwoMiddle runs began with **1.12 m**. The 1.20 m worksheet variant is a different condition.

Both two-box options replaced the original 313.14 cm route. That plan specified a right turn of 45°, 0.5657 m, a left turn of 81.87°, 2 m, a right turn of 81.87° and 0.5657 m. The revised planning notes estimated contact with the large box in about 30% of modeled runs when starting with the nose aligned at E. This prompted a revised middle path.

## Planning estimates from the historical notes

These are calculations based on the earlier calibration. They assume a 60 × 45 cm body envelope with an allowance for leg swing. The estimates for 35°, 40° and 75° turns were inferred from 45° data. The original notes do not specify a seed or denominator for every percentage. No simulation was rerun for this archive.

| Initial heading | TwoMiddle | TwoLeft |
|---|---|---|
| Aligned with H | About 7 cm, about 1 contact per 100 | About 43 cm |
| 5° left | About 6 cm, about 2 contacts per 100 | About 51 cm |
| 5° right | About 1 cm, over 30% contact | About 34 cm |
| 10° left | About 90% contact | About 57 cm |
| 10° right | Contact in every modeled case reported | About 25 cm |
| Forward endpoint when aligned | 239–251 cm | 228–250 cm |
| Left endpoint when aligned | 38–54 cm | 29–84 cm |

With about 3° of heading error and 3 cm of position error, the model reported 7–8% contact for TwoMiddle and 0 contacts in 3,000 calculations for TwoLeft. For One, clearance estimates were about 36 cm when aligned, 22 cm at 5° right and 9 cm at 10° right. The aligned endpoint ranges were 237–256 cm forward and 33–77 cm left. None of these estimates establishes safe clearance.

## Protocol and records

The three repeats of each condition were intended to use the same route, box geometry and starting pose. Route extensions were excluded. An abort consumed a trial ID, while a failure to stand did not. A retry could never replace the original record. The 21:40 S02 check with the box shifted 15 cm to the right belongs to a separate condition.

Each subfolder of [runs](runs/) contains a run.json form, event log and telemetry table. The desktop program regenerated the summary from the forms. The independent endpoint fields are `x_forward_cm` and `y_left_cm`. The `robot_est_*` values are the robot's estimates. See the [Layout B](https://github.com/allentangzm/Gate2D/tree/main/hardware/layout_b) and [Layout C](https://github.com/allentangzm/Gate2D/tree/main/hardware/layout_c) video analyses.

The historical interface included a connection check, a host override and separate run and stop launchers. Offline examples from this directory are shown below.

```sh
python3 -B d1run.py list
python3 -B d1run.py show P62
```

The team adapted the Day 5 software with AI assistance. The original development notes described mock testing and the three completed one-box runs before the two-box trials. The final records now include the three middle-route runs. Codex assisted with the English archive and offline checks.
