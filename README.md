# D1 field records

This private archive contains the Mac programs and the records from two stages of the Gate2D study. The 20 completed physical runs used fixed commands. These data do not measure V6 performance on the D1.

| Study | Trial IDs in this repository | Records | Telemetry samples |
|---|---|---:|---:|
| [Day 5 · Open field](runs/results.csv) | P47–P60 | 14 | 44,387 |
| [Day 6 · One or two boxes](D1_Run_Box/README.md) | P61–P66 | 6 | 22,445 |

**Historical source only. Do not deploy it.** Front obstacle protection was off in these runs. The original programs could not rely on an independent emergency stop. A remote stop request depended on a working network. The repository uses redacted connection details and English event labels for offline review.

[Verification and provenance](ARCHIVE.md) · [Day 6 data](D1_Run_Box/runs/results.csv) · [Day 6 route options](D1_Run_Box/README.md#two-box-routes) · [Gate2D field analysis](https://github.com/allentangzm/Gate2D/tree/main/hardware)

## Day 5 · P46–P60

The task was to reach a target 240 cm forward and 40 cm left of E. All three routes used a 30-second standing hold for measurement. The schedule allocated five trials to each route. P46 had separate earlier attempts and was already marked as used when this program began with P47 Late.

| Route | Planned sequence | Records here |
|---|---|---:|
| Early | Left 45°, forward 0.566 m, right 45°, forward 2 m | 4 |
| Late | Forward 2 m, left 45°, forward 0.566 m | 5 |
| Direct | Left 9.46°, forward 1.2166 m twice | 5 |

Late omitted the last turn back to the original heading in every repeat. The score used position only, and an extra turn could introduce error. The schedule was randomized before collection. A change of order or a retry required a separate confirmation. An aborted trial retained its ID. A failed start without motion did not consume an ID. The protocol prohibited extending a route or replacing an original result with a retry.

P46 had two supplementary remote completions on December 22 at 17:41 and 17:54. Neither belongs to the 14 records here. The [open-field analysis](https://github.com/allentangzm/Gate2D/tree/main/hardware/empty) documents the separate attempts.

## Historical field procedure

1. The operator connected the Mac and D1 to the same Wi-Fi network. SSH handled authentication directly. The recording program did not store the password.
2. The early setup sheet specified a prone robot centered at E facing H. The operator later clarified that the nose was aligned with the lower edge of E. The standing back marker and the floor reference must be distinguished in any reanalysis.
3. The operator cleared the route and the area ahead, stood to the side and started a recording covering the start and finish.
4. The Mac launcher selected the next scheduled slot. The software displayed its checks and required explicit confirmation. Enter alone at the confirmation prompt canceled the attempt.
5. During the final standing hold, the intended measurements used two floor marks beneath the body center and the nose. Lying down shifts the body, so a prone measurement would change the reference.
6. After the robot lay down, the form asked for forward and left displacement, distance from the nose mark to the wall, any contact, the video filename and notes. The team then reset the robot for the next slot.

### Stop behavior in the original notes

Enter during motion, Ctrl-C, closing the terminal or the separate stop launcher requested a stop. The notes estimated about eight seconds to reach a prone position. During an outage the request might not arrive, and the robot could continue along the route. The active program warned the operator to stay out of its path and retried a pending request after reconnection. These are historical observations and assumptions. The estimates are not guarantees.

### Reading the records

- [runs/results.csv](runs/results.csv) has one row per attempt. Each trial directory contains a run.json form, an event log and a raw telemetry CSV. The original program rebuilt the summary from the individual forms when saving a run.
- The fields `x_forward_cm` and `y_left_cm` were intended for independent measurements. The original blanks are preserved. The `robot_est_*` fields are onboard estimates. Use separate video analysis for independently estimated positions.
- Twelve original forms report no contact. P59 and P60 have blank contact fields. The operator later reported no contact for both, giving 0 contacts in 14 reports when follow-up evidence is included. Preserve that distinction.
- The recorded `front_avoidance` value was `off`. Keep these observations separate from earlier runs with protection enabled.

### Reviewing the software offline

The original interface used `list` for the schedule and results, `show` for a route preview, `check` for a remote status query and trial IDs for individual selections. The host could be overridden with `D1_HOST`. The launchers were `run.command` and `stop.command`. The archive retains these files for inspection. The following examples are offline only.

```sh
python3 -B d1run.py list
python3 -B d1run.py show P48
python3 -B test_archive.py
```

The original development note described mock tests of completion, stopping and disconnection before the first physical trial. The run folders document subsequent field use. Codex assisted with programming, source preparation, English text and consistency checks.
