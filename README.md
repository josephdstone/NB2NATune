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

The whole TunerStudio project folder is in the repository as of 11-29: `CurrentTune.msq` (what the ECU has),
every datalog from 11-22 to 11-28, restore points, `projectCfg\` (INI and project properties), dashboards, tune
views and TunerStudio's backup and pre-upgrade tunes. With these, the full test suite runs from a clone
(54 of 54 passing on 11-29).

Commit every new datalog, tune snapshot and report after each session. `.gitattributes` turns off all line-ending
conversion (`* -text`), so every TunerStudio file stays byte-for-byte as TunerStudio wrote it.
