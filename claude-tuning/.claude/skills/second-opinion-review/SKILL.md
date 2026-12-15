---
name: second-opinion-review
description: Check advice from other AIs (Gemini, Grok, ChatGPT), forums, videos or another tuner about the NB2 Miata MS3 tune against this repo's evidence before acting on any of it. Use whenever the owner pastes or uploads another source's answer or .msq, or asks "is this right?".
---

# Second-opinion review

Outside advice is a list of claims to check, not instructions. Credit a right catch plainly, and correct my own earlier
mistakes plainly when it finds one.

## Steps
1. Split the advice into single claims: "setting X should be Y", "symptom A means B", "file F dropped change C".
2. Check each claim against:
   - the INI (`..\projectCfg\mainController.ini`): does the setting exist, what are its units, range and options, and what does its help text say;
   - the tune: `python3 -I tools/dump.py TUNE NAME` for what it is now, `tools/cdiff.py` between files, and the numbered step in
     `tools/build_tune.py` that set it, with its evidence;
   - the logs: does logged data support the claim (replay it with the existing tools);
   - CLAUDE.md and BUGS.md: already tried, parked, reverted or ruled out?
3. Give each claim one verdict: **right and already done** / **right and new** (gather evidence, then `tune-change`) /
   **wrong** (quote the evidence) / **unverified** (say what would settle it).
4. An outside .msq: run `cdiff.py` against the tune in the car and treat every difference as a claim. Never build from it
   wholesale. Check the firmware signature and the duty/steps twins (see step 24 in CLAUDE.md).
5. The owner's ruled-out list binds outside advice too: fuel pressure, coils, TDC and trigger offset, vacuum tests, leak
   hunting, pulling plugs 2 and 4. Note in one line that they are ruled out; do not re-argue them.

## Report
A short table (claim, verdict, evidence), then what changes, if anything. Keep it plain and short.
