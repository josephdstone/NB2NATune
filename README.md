# NB2NATune

Tuning project for Joe's 2002 Mazda Miata (NB2, 1.8 BP-Z3 with VVT) on an AMP EFI MS3 Pro plug-and-play ECU
(MSPNP Pro MM0105, firmware MS3 1.6.1, signature "MS3 Format 0592.13P"), at about 6,000 ft.

All files for this project are kept in this repository. The layout mirrors the TunerStudio project folder, so
the tools' relative paths (`..\DataLogs`, `..\projectCfg`) work straight from a clone.

```
projectCfg\mainController.ini   firmware definition (AMP/EFI Analytics): every setting, range, unit and option
DataLogs\*.mlg                  datalogs (MLVLG v2), named YYYY-MM-DD_HH.MM.SS.mlg
claude-tuning\                  tuning workspace: CLAUDE.md, tools, tunes, reports, and project skills in .claude\skills\
Ms3Studio\                      C#/.NET 8 TunerStudio replacement (not compiled yet; see its README)
```

## Use

- **Tuning:** open Claude Code in `claude-tuning\`. It reads `CLAUDE.md` and the skills automatically. The tools
  need Python 3 (`py -3`) and use only the standard library. Rebuild and test commands are in `claude-tuning\CLAUDE.md`.
- **Ms3Studio:** open Claude Code in `Ms3Studio\`. It needs the .NET 8 SDK.

The easiest setup is to make a clone of this repository your TunerStudio project folder. TunerStudio then
saves new logs and `CurrentTune.msq` straight into the repo, ready to commit.

## Keeping it complete

Commit every new datalog, tune snapshot and report. These files are still missing and only exist on Joe's PC:

- `DataLogs\` from 11-24 to 11-28 before 21:13. The full test suite replays the 11-25 to 11-28 logs, and checks
  some by name (16:51:28 warm-up, 17:12:31 and 17:17:01 hot restarts).
- `CurrentTune.msq` and TunerStudio's own project files (`projectCfg\project.properties` and the rest of
  `projectCfg\`), plus any restore points.

`.gitattributes` keeps `.msq`, `.ini` and `.mlg` files byte-for-byte. Git must never convert their line endings:
TunerStudio expects ISO-8859-1 with the exact line endings it wrote.
