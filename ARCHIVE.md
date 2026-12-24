# D1_Run | Day 5 source archive

Historical source and 14 physical records, P47 through P60. P46 is documented separately. The original local files remain untouched. The archive replaces the private host, login, home path and operator identifier. The transient lock is excluded. The archived launchers have no executable bit. No controller software is installed by this snapshot. Do not use this archive for motion. The historical program disables forward obstacle protection and depends on network connectivity for remote stopping.

All 14 run records report completion. Twelve report no contact. Two have unknown contact status. Blank video and independent endpoint fields are preserved. Onboard estimates do not establish independent accuracy. Physical trials used a fixed schedule. No simulation or motion was run in preparing this archive. Codex assisted redaction, file pairing checks and documentation.

## Day 5 corrections and Day 6 source

The operator subsequently confirmed no contact on P59 and P60. This brings the reported total to zero contacts across 14 known outcomes for P47–P60. The original two blanks remain in the historical data.

[D1_Run_Box](D1_Run_Box/) preserves the Day 6 desktop source, launchers and original notes. Host, username and operator name were replaced. Launchers have no executable bit. The snapshot includes no run folders or recordings. The program disables forward protection. Do not deploy this archive. A defined route does not establish that a trial was attempted or that it is safe. See the [Layout B observations](https://github.com/allentangzm/Gate2D/tree/main/hardware/layout_b) for the three recorded trials. Codex assisted redaction and checking.

## Code and record formats

The source comments, terminal messages, input prompts and shell launchers now use English. The archive still uses redacted connection details and non-executable launchers. The case-sensitive confirmation words are `GO`, `REPEAT` and `SKIP`. Empty start confirmations cancel. The historical notes and data retain their original language. The eight strings in `controller_labels.json` are exact labels emitted by the original controller. Translating them would break legacy log matching.

Run `python3 -B test_archive.py` to check the parser with recorded data and simulated responses. The tests block external processes and replace the transport. They check cancellation, stand failures, aborted trials and the 14 saved endpoint records. Codex assisted with localization and offline verification. This archive has no hardware validation for the revised interface.
