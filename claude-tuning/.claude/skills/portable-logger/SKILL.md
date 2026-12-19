---
name: portable-logger
description: Design and build a laptop-free datalogger for the NB2 Miata MS3 so the owner can log drives with a phone or tablet - rolling log files like TunerStudio's. Use when the owner asks about portable logging, SD logging, or data capture without a laptop.
---

# Portable logger

Goal (owner): permanently connected to the ECU, rolling log files like TunerStudio, all channels from the ECU, easily portable, viewable on a phone or tablet.

## Verified in the INI (`projectCfg/mainController.ini`)
- Firmware signature `MS3 Format 0592.13P`, serial 115200 baud, realtime data via the "A" command (ochBlockSize 512).
- MS3 supports SD card logging (`log_style_on2`: Disabled / Always / Button / Trigger). Whether the MM0105 board has an SD slot is **unverified**; ask the owner or check AMP's documentation before planning on it.
- The AMP kit includes a serial tuning cable (USB-to-serial adapter).

## Options (pick with the owner)
1. **ECU SD card**, if the board has a slot: zero extra hardware, files in MLG format, copy off by hand. Check log channel count and rate in the INI and AMP docs.
2. **Android TunerStudio** with USB-OTG and the serial adapter: lowest effort, logs like the laptop. Needs Android; iPhone cannot do this.
3. **Custom logger**: a small computer (Raspberry Pi or ESP32 with a USB-serial link) polling the "A" command, writing rolling MLG/CSV files, with a phone web page for status. Most work; most control. Must use the same channel names as the .mlg so `tools/mlglib.py` reads the files.

## Before building anything
Ask once: Android or iPhone? Does the ECU board have an SD slot? Then recommend one option. Never write to the ECU (read-only polling; no burn commands).

Related: log-triage, drive-plan.
