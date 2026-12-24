# Data provenance and offline verification

[Open-field trials](README.md) · [Box trials](D1_Run_Box/README.md) · [Backup source](D1_Run_Box/backup_20261223_left_detour/)

This archive contains the Day 5 and Day 6 desktop programs, the older left-detour variant, two results tables and 20 physical run folders. It contains no robot firmware, video, credentials or live validation of the English interface. The original research files remain separate.

| Dataset | Forms | Event logs | Event lines | Telemetry CSVs | Telemetry rows |
|---|---:|---:|---:|---:|---:|
| P47–P60 | 14 | 14 | 676 | 14 | 44,387 |
| P61–P66 | 6 | 6 | 408 | 6 | 22,445 |
| Total | 20 | 20 | 1,084 | 20 | 66,832 |

## Evidence

- The 20 run.json files, two results.csv summaries and 20 telemetry CSVs retain their original bytes. Empty fields stay empty. The on-device recorder used its own time base. Pair filenames using the form, without inferring synchronization from the two filename timestamps.
- Each event log is an English rendering of one controller log. The preparation check compared every signed numeric token on each corresponding line with its source. Event order, timing, route numbers, headings, signs, trace filenames and exit codes were preserved. Home paths were shortened. These logs are derived text, distinct from the raw controller files.
- The eight entries in [controller_labels.json](controller_labels.json) match the English event text. The archived readers expect that vocabulary. Keep the original reader and labels with the original device logs. Do not substitute these files on a robot.
- P59 and P60 retain blank contact fields. The operator later reported no contact. The latest P65 form records no contact after follow-up. Controller completion alone cannot establish contact status or independent endpoint accuracy.
- The two-box figure is an English illustration of the historical model. It was localized using the built-in image generation tool. Consult the tables and logged commands for exact distances. It is unsuitable for coordinate extraction, calibration or measuring clearance.
- The Mac launchers retain their names without executable permissions. The host, account, home directory and operator name were redacted. The original program used disabled front protection and network-dependent stopping. Do not use this archive to control hardware.
- Codex assisted with the source, documentation, figure, event-label mapping and verification. The field team supplied the original measurements and observations. No new physical trial or simulation was conducted during preparation.

## Verify the archive

From the repository root on macOS or another Unix system with Python 3, run the following commands.

```sh
python3 -B test_archive.py
python3 -B d1run.py list
python3 -B D1_Run_Box/d1run.py list
python3 -B D1_Run_Box/d1run.py show P62
```

The tests use temporary output folders, block external processes and replace the transport with mocks. They compare all 20 parsed event logs against their forms, verify the summary rows and telemetry references, test cancellation and failure handling, and distinguish the two choices in the revised program. The examples above read local files only. The checks do not establish controller safety, hardware performance or a general collision probability.
