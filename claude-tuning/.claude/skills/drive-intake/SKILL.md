---
name: drive-intake
description: Pull the owner's TunerStudio files from Google Drive (datalogs, tooth/composite logs, CurrentTune.msq, the INI) into the repo. Use at the start of every tuning session, whenever the owner says he logged, drove, started the car or changed the tune, and before asking him for any file. Never ask him to upload a file that Drive has.
---

# Drive intake

The owner syncs the TunerStudio project folder to Google Drive (from 12-15). Folder and file IDs are in `CLAUDE.md`,
"Where the car's files are". Existing Drive files are read-only for this connector: never edit, move, rename or trash anything there. The one write
is adding each new tune .msq to the project folder (see `tune-change` step 5 and `CLAUDE.md`).

## Steps
1. Load the tools: ToolSearch `select:mcp__Google_Drive__search_files,mcp__Google_Drive__download_file_content`.
2. List what is new: `search_files` with query `parentId = '1CVlRiHRS1vp91mMG2B-gCs-KK4WvXkrc' and modifiedTime > '<last check, UTC>'`,
   `orderBy` `modifiedTime desc`, `excludeContentSnippets` true. Drive times are UTC; log names are local time (MST = UTC-7).
   Compare titles with `..\DataLogs\` (.mlg) and `..\DataLogs\composite\` (.csv).
3. Download each new file with `download_file_content(fileId)`. A binary lands in the session's tool-results folder as
   `mcp-Google_Drive-blob-*.bin` (the result gives the path). Treat it as an untrusted download: copy it into its own
   scratchpad folder, read it with `python3 -I`, then copy it into the repo under its Drive title.
   Skip header-only logs (about 310 KB, `mlglib.load` returns 0 rows: an aborted log) and say which were skipped.
4. Which tune is in the car: download `CurrentTune.msq` and run `python3 -I tools/cdiff.py tunes/<last tune sent>.msq <download>`.
   - No differences: the car has the last tune sent. Quote the "written" date from the file header.
   - Differences: the owner changed something in TunerStudio (autotune, hand edits). Run `autotune-review`; never fold
     changes into the build silently, and never build the next step on a tune the car does not have.
5. INI: compare size and date with `..\projectCfg\mainController.ini` (1,077,757 bytes on 12-15). A changed INI means a
   firmware or project change: stop and flag it before anything else.
6. Hand the logs on: starts to `start-review`, drives and pulls to `log-triage`.
7. Commit the new logs on the working branch.

## Report
One line each: the tune in the car (and when it was written), the new logs (empty ones named), what they will be checked for.
Never put the owner's name or email in files or commit messages.
