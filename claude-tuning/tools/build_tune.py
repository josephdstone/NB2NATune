"""Apply the reviewed changes to CurrentTune.msq and write a new file. Byte-preserving outside edited values."""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, 'rb').read().decode('latin-1')

def set_scalar(name, value):
    global t
    rx = re.compile(r'(<constant[^>]*\bname="%s"[^>]*>)([^<]*)(</constant>)' % re.escape(name))
    m = rx.search(t); assert m, name
    t = t[:m.start(2)] + value + t[m.end(2):]

def set_array(name, values):
    """Replace numeric tokens in order, keeping whitespace and each token's decimal count."""
    global t
    rx = re.compile(r'(<constant[^>]*\bname="%s"[^>]*>)(.*?)(</constant>)' % re.escape(name), re.S)
    m = rx.search(t); assert m, name
    body = m.group(2)
    toks = list(re.finditer(r'-?\d+(?:\.\d+)?', body))
    assert len(toks) == len(values), (name, len(toks), len(values))
    out, pos = [], 0
    for tok, v in zip(toks, values):
        dec = len(tok.group().split('.')[1]) if '.' in tok.group() else 0
        out.append(body[pos:tok.start()]); out.append(('%.' + str(dec) + 'f') % v); pos = tok.end()
    out.append(body[pos:])
    t = t[:m.start(2)] + ''.join(out) + t[m.end(2):]

def get_array(name):
    m = re.search(r'<constant[^>]*\bname="%s"[^>]*>(.*?)</constant>' % re.escape(name), t, re.S)
    return [float(x) for x in m.group(1).split()]

# 1. Barometer limits for 6,000 ft and mountain driving
set_scalar('baro_lower', '60.0')
set_scalar('baro_default', '81.0')

# 2. AFR target and 3. VVT target looked up by % of barometer (throttle-equivalent load), not absolute MAP
set_scalar('afrload', '"% baro"')
set_scalar('vvt_opt7_yaxis', '"% baro"')

# 2b. Full-load AFR row (100% baro) for power with margin; rows above 100 copy it (NA engine never sees boost)
afr = get_array('afrTable1')                       # 12x12, file order: lowest load row first
wot = [13.0, 13.0, 13.0, 13.0, 13.0, 13.0, 12.9, 12.8, 12.8, 12.8, 12.6, 12.6]
loads = get_array('amap_table1')
rpms = get_array('arpm_table1')
orig = list(afr)
def i1(b, x):
    if x <= b[0]: return 0, 0, 0.0
    if x >= b[-1]: return len(b)-1, len(b)-1, 0.0
    for i in range(len(b)-1):
        if b[i] <= x <= b[i+1]: return i, i+1, (x-b[i])/(b[i+1]-b[i])
def old_target(rpm, kpa):
    c0, c1, fx = i1(rpms, rpm); r0, r1, fy = i1(loads, kpa)
    return (orig[r0*12+c0]*(1-fx) + orig[r0*12+c1]*fx)*(1-fy) + (orig[r1*12+c0]*(1-fx) + orig[r1*12+c1]*fx)*fy
BARO_HOME = 80.8   # logged barometer at home (kPa)
for r, ld in enumerate(loads):
    if ld >= 100.0:
        afr[r*12:(r+1)*12] = wot
    # Idle/start columns (<=1400 rpm), loads 70%+: keep exactly what the MAP-based table gave at home,
    # so the start flare and idle are unchanged by switching the axis to % baro.
    if ld >= 70.0:
        for c, rp in enumerate(rpms):
            if rp <= 1400:
                afr[r*12+c] = round(old_target(rp, min(ld, 100.0) * BARO_HOME / 100.0), 1)
set_array('afrTable1', afr)

# 3b. VVT table, lowest rpm column (1600 rpm; the ECU also uses it at idle, below 1600):
#     keep exactly what the MAP-based table gave at home altitude, so idle cam position is unchanged.
vt = get_array('vvt_timing1'); vrpm = get_array('vvt_timing_rpm'); vload = get_array('vvt_timing_load')
vorig = list(vt); nv = len(vrpm)
def old_vvt_col0(kpa):
    r0, r1, fy = i1(vload, kpa)
    return vorig[r0*nv]*(1-fy) + vorig[r1*nv]*fy
for r, ld in enumerate(vload):
    # up to 80% load keep the cam parked at 0 near idle, as the tune already does below 60 kPa
    vt[r*nv + 0] = 0.0 if ld <= 80.0 else round(old_vvt_col0(ld * BARO_HOME / 100.0), 1)
set_array('vvt_timing1', vt)

# 4. Rev limiter: fuel cut (catalyst-safe) instead of spark cut; coolant-based hard limit
set_scalar('RevLimOption_spkcut', '"Off"')
set_scalar('RevLimOption_fuelcut', '"On"')
set_scalar('RevLimCLTbased', '"CLT based"')
set_array('RevLimRpm1', [4000, 4500, 5000, 5500, 6000, 6500, 7000, 7000])   # at 32,68,100,120,140,160,180,200 F
set_scalar('TpsBypassCLTRevlim', '101.0')

# 5. Accel enrichment: more fuel on fast tip-ins. taeTime stays at 0.2 s, as in the car (11-29: the build matches
#    CurrentTune.msq; the 0.25 s taeTime was never loaded).
set_array('taeBins', [6, 17, 32, 40])

# 7. Idle fuel (VE) cells: logs since the 11-25 16:47 VE change show warm idle 3-5% rich with EGO pulling 4-7%
#    (bilinear-weighted analysis, 26 logs; cells with tight spread only)
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for (kpa, rpm), new in {(45.0, 900.0): 67.8, (45.0, 1200.0): 71.7, (50.0, 900.0): 70.5, (50.0, 1200.0): 73.4}.items():
    ve[fm.index(kpa)*16 + fr.index(rpm)] = new
set_array('veTable1', ve)

# 8. Warm-up enrichment: 16:51 warm-up log (CLT 110->187 F, steady idle) shows 110-140 F about 3% richer than fully warm
wue = get_array('wueBins'); tt = get_array('tempTable')
wue[tt.index(100.5)] = 109.0     # was 111
wue[tt.index(136.0)] = 105.0     # was 108
set_array('wueBins', wue)

# 9. Hot-restart afterstart enrichment (175/200/225 F only): two hot restarts (177/182 F) go lean (15.8-16.2) 6-8 s
#    after firing, exactly when ASE runs out, with rpm sagging ~90 below target. Gentler, longer taper (grid-searched):
pct = get_array('asePctTable'); cnt = get_array('aseCntTable'); ax = get_array('temp_table_p5')
for temp, p_new, c_new in ((175.0, 28, 330), (200.0, 29, 330), (225.0, 31, 300)):
    k = ax.index(temp); pct[k] = p_new; cnt[k] = c_new
set_array('asePctTable', pct); set_array('aseCntTable', cnt)

# 10. A/C idle-up: 17:29 log, compressor engagement dropped rpm 155 below target for ~0.7 s; at steady state the
#     valve needed +9.4% (adder was 7.84%). Adder to 24 steps of 0.392% = 9.408%, and 500 ms head start before the clutch.
#     11-29: the build matches the car, which kept the adder at 7.84% (20 steps); only the 500 ms delay was loaded,
#     and the A/C dip measured 40-65 rpm with it.
set_scalar('ac_idleup_delay', '500.0')

# 11. Cold-start afterstart enrichment length (0/25/50/75 F only): The owner set these in TunerStudio on 11-28 at 21:26.
#     Evidence: the 21:13 start (69 F, old counts, ASE 6.9 s) ran 16.5 AFR (1.13 x target) within 1.5 s of ASE
#     ending; the 21:43 start (84 F, new counts, ASE 9.7 s) stayed at 1.02 x target there. One start each.
cnt = get_array('aseCntTable')
for temp, c_new in ((0.0, 520), (25.0, 520), (50.0, 520), (75.0, 500)):
    cnt[ax.index(temp)] = c_new
set_array('aseCntTable', cnt)

# 12. Loaded part-throttle fuel (first pass, capped at +10%): the 11-29 12:11 drive (first drive after the ECU move)
#     ran 15.9 AFR against a 13.1 target at 76-81 kPa, 1400-3900 rpm, with EGO adding 5-10%: fuel factor 1.25
#     (n=691, lag-shifted, no accel enrichment, warm). Per cell 1.09-1.30 at 60-90 kPa, 1400-4300 rpm. Earlier logs
#     were already lean there (11-25 16:03 1.11, 11-28 17:12 1.09). Raise those cells by min(measured, 1.10). The
#     100 kPa row gets +10% as well, so VE keeps rising with MAP (at home full throttle is about 81 kPa).
ve = get_array('veTable1')
for kpa in (60.0, 70.0, 80.0, 90.0, 100.0):
    for rpm in (1400.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0):
        f = 1.09 if (kpa, rpm) == (60.0, 1400.0) else 1.10
        k = fm.index(kpa)*16 + fr.index(rpm)
        ve[k] = int(ve[k] * f * 10 + 1e-9) / 10.0     # round down to 0.1 so the cap is never exceeded
set_array('veTable1', ve)

# 13. Closed-loop idle uses vehicle speed for engine state: in the same drive the idle PID engaged at 17 mph while
#     coasting with the clutch in (rpm falling slower than the 1100 rpm/s decel threshold), ramped its target from
#     2000 to 950 rpm in 1 s and closed the valve to 21% (warm idle needs ~37%); rpm fell through 950 and stalled at
#     144 s. The INI: "When VSS is enabled for engine states, this setting should be set just above the vehicle
#     speed where idle operation is desired." VSS works (logged up to 26 mph); threshold stays 4.9 mph.
set_scalar('engine_state_flags_use_vss', '"Use VSS"')

# 14. Idle valve dashpot on throttle lift: in the 11-29 12:11 drive and the 12:26 warm blips (MAT 83-94 F after long
#     idling), every return to idle undershot the 950 target by 60-470 rpm (477 rpm at 12:26 +16 s), going lean
#     (17-18 AFR) as it fell. On lift the valve goes to about 33 % (initial value at that MAT + 3.136 % adder) while
#     steady warm idle needs 36-38 %. The INI: "Should be set to a value that results in RPM being slightly above
#     the target RPM." Adder 8 -> 20 steps of 0.392 % (3.136 -> 7.84 %) lands the valve at about 38 %.
set_scalar('pwmidle_dp_adder', '7.840')

# 22. Dashpot, second pass (12-01 16:40 -> 16:57 logs): the idle valve position at throttle release falls as the engine warms
#     (40.0 / 38.8 / 37.2 / 36.1 %) while steady idle needs 38-41 %, and the rpm sag after each release grows with it: lowest rpm
#     against the idle target +76 / -7 / -18 / -187 (worst 609 rpm, 9 releases at 16:57, CLT 131-137 F). At 40 % the sag was
#     about zero. +4.7 % (12 steps of 0.392) puts the release position back at about 40.8 %. INI limit 20 %.
set_scalar('pwmidle_dp_adder', '12.544')

# 15. Loaded part-throttle fuel, second pass (12-01). Step 12 (+10%) was loaded 11-29 12:26. Per-cell residual lean after
#     step 12 = measured factor on the old VE in the 11-29 12:11 drive / step-12 ratio (cells with weight >= 3):
#     60 kPa 1.00-1.04, 70 kPa 1.04-1.13, 80 kPa 1.08-1.18, 90 kPa 1.16-1.18. Check: the blips logged after step 12 was
#     loaded (12:26 >43 s, 12:32, n=44) read 1.09 lean against 1.13 predicted, so the prediction runs about 4% high.
#     Applied: min(1.08, residual x 0.96), cells with residual x 0.96 > 1.01 only. Rounded down to 0.1. Rows above are
#     raised only where needed to keep VE rising with MAP (they are barely used at 6,000 ft, where full load is 81 kPa).
ve = get_array('veTable1')
for kpa, rpm, f in ((70.0, 2000.0, 1.036), (70.0, 2600.0, 1.056), (70.0, 3100.0, 1.018), (70.0, 3700.0, 1.08),
                    (80.0, 1400.0, 1.032), (80.0, 2000.0, 1.08), (80.0, 2600.0, 1.08), (80.0, 3100.0, 1.08),
                    (80.0, 3700.0, 1.08), (80.0, 4300.0, 1.08), (90.0, 2000.0, 1.08), (90.0, 2600.0, 1.08)):
    k = fm.index(kpa)*16 + fr.index(rpm)
    ve[k] = int(ve[k] * f * 10 + 1e-9) / 10.0
for rpm in (1400.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0):
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 16. Accel-enrichment trigger (12-01 16:07 log + 11-29 drive): time-based AE only fires above tpsThresh = 15 %/s, so a
#     gentle roll-on gets nothing. Measured 0.2 s later at 900-2600 rpm, warm, mixture / target by TPSdot: 2-6 %/s 1.10 lean
#     (n=248), 6-12 1.08 (n=57), 12-20 1.06 (n=41), 20-40 1.03, above 40 on target. AE active on only 15-49 % of the
#     moments below 20 %/s. The owner: "below 2100 rpm it felt like timing or fuel ratio was off". Lowered to 3 %/s; at idle the
#     throttle signal exceeds 3 %/s on 0.04 % of 137k closed-throttle samples, so noise won't trigger it. The first
#     taeBins point (6 %) matches the measured 6-10 % lean.
set_scalar('tpsThresh', '3.0')

# 17. EXPERIMENT (12-01 16:18 + all 12-01/11-29 logs, tools/camlean.py): at steady throttle the mixture is on target while
#     the VVT cam is still (median 1.007, n=3,261) and runs 13-14 % lean while it is advancing (n=298, 5-60 deg/s), 17-25 %
#     lean with rpm held steady in 1750-2750 rpm. The owner: "below 2100 it felt off, above it smooth". The ECU shifts injection
#     timing with the actual cam angle ("Cam 1 / Actual", AMP default; the logged timing swings 20-40 deg during a roll-on),
#     and MS3 owners report erratic fuelling when VVT engages. Switched off so the effect can be tested on its own:
#     re-run camlean.py on the next logs; moving should fall toward the still value (~1.0). To revert: "Cam 1".
set_scalar('vvt_opt5_add1', '"Off"')

# 18. Spark advance, 1500 and 2000 rpm columns, 40-60 kPa rows (12-01; the owner lifted the no-timing rule: "check idle to 2k rpm,
#     that's the problem ... proceed with timing"). The table runs 16.5 / 19.5 / 26.0 / 33.7 deg at 1200 / 1500 / 2000 / 2600 rpm
#     at 50 kPa (the normal light-load cruise at 6,000 ft), so below about 2100 rpm the engine runs 7-14 deg less advance than
#     above it, where the owner feels the flatness go away. +3.5 deg at 1500 and +4.0 deg at 2000, never above the same row's 2600
#     rpm value (so no new advance is used that the table doesn't already use at 2600). Idle (900-1200 rpm columns), loads above
#     60 kPa and everything at 2600 rpm and up are untouched. Light load: knock risk is low; listen for pinging anyway.
adv = get_array('advanceTable1'); sr = get_array('srpm_table1'); sm = get_array('smap_table1')
for kpa in (40.0, 45.0, 50.0, 55.0, 60.0):
    r = sm.index(kpa)
    cap = adv[r*16 + sr.index(2600.0)]
    for rpm, add in ((1500.0, 3.5), (2000.0, 4.0)):
        k = r*16 + sr.index(rpm)
        adv[k] = round(min(adv[k] + add, cap), 1)
r = sm.index(65.0)      # half step on the 65 kPa row so there is no 4-5 deg cliff between 60 and 65 kPa
for rpm, add in ((1500.0, 1.8), (2000.0, 2.0)):
    k = r*16 + sr.index(rpm)
    adv[k] = round(min(adv[k] + add, adv[r*16 + sr.index(2600.0)]), 1)
set_array('advanceTable1', adv)

# 19. Spark advance, 950 and 1200 rpm columns, 45-65 kPa rows (12-01 16:40 log; the owner: "the main problem is still 1,000 to about
#     2,000 rpm, it's getting better"). Engine acceleration in neutral at 5-20 % throttle is weakest right off idle (1000-1249
#     rpm 230-260 rpm/s against about 1000 rpm/s above 1250), and with TPS above 1 % the table gives only 14-17 deg at
#     900-1200 rpm (the ECU runs 8-10 deg at closed-throttle idle). +3 deg at 950 and +4 deg at 1200, capped at each row's
#     1500 rpm value so the ramp keeps rising. Closed-throttle idle uses the idle-advance logic, not these cells.
adv = get_array('advanceTable1')
for kpa in (45.0, 50.0, 55.0, 60.0, 65.0):
    r = sm.index(kpa); top = adv[r*16 + sr.index(1500.0)]
    for rpm, add in ((950.0, 3.0), (1200.0, 4.0)):
        k = r*16 + sr.index(rpm)
        adv[k] = round(min(adv[k] + add, top), 1)
set_array('advanceTable1', adv)

# 21. Spark advance at higher load, low rpm (12-01 16:40-16:51 logs; the owner: "still needs work down low rpm"). Opening the throttle
#     in neutral takes MAP to 76-81 kPa within 0.3 s, so a roll-on runs mostly in the 70-80 kPa rows, which steps 18-19 did not
#     touch (12-17 deg at 950-1500 rpm). Rows 70 and 75 only (not the 80 kPa row, which is full throttle at 6,000 ft): +1.5 deg at
#     950, +2.0 at 1200, 1500 and 2000 rpm, each kept at least 0.5 deg below the 65 kPa row's value in the same column so advance
#     still falls with load. NOTE: the knock input is disabled (knk_option), so the logged 'Knock in' channel always reads 0;
#     listening by ear is the only check.
adv = get_array('advanceTable1')
for kpa in (70.0, 75.0):
    r = sm.index(kpa); r65 = sm.index(65.0)
    for rpm, add in ((950.0, 1.5), (1200.0, 2.0), (1500.0, 2.0), (2000.0, 2.0)):
        k = r*16 + sr.index(rpm)
        adv[k] = round(min(adv[k] + add, adv[r65*16 + sr.index(rpm)] - 0.5), 1)
set_array('advanceTable1', adv)

# 20. Fuel off idle (12-01 16:30/16:40/16:45 logs, 1000-1800 rpm, MAP >= 50 kPa, throttle open, no accel enrichment): after
#     steps 16-19 the engine pulls harder there and runs 5 % lean (1.05, n=49-79 per band). Per cell: 60 kPa/1200 1.052,
#     70 kPa/1200 1.115, 70/1400 1.069, 80/1200 1.068, 80/1400 1.101 (weights 3-15). Applied min(1.06, factor x 0.96).
#     Rows above are raised only where needed to keep VE rising with MAP.
ve = get_array('veTable1')
for kpa, rpm, f in ((60.0, 1200.0, 1.01), (70.0, 1200.0, 1.06), (70.0, 1400.0, 1.026), (80.0, 1200.0, 1.025), (80.0, 1400.0, 1.057)):
    k = fm.index(kpa)*16 + fr.index(rpm)
    ve[k] = int(ve[k] * f * 10 + 1e-9) / 10.0
for rpm in (1200.0, 1400.0):
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 23. Idle timing assist, softer (12-01 17:03 log, the owner: shaky at idle and steady 1250-1700): at idle the idle-correction
#     advance swings a median 3.4 deg inside one second (rpm sd 23) while at 1250-1700 it is off and rpm sd is 17. The AMP table
#     answers a 25-rpm error with 1 deg and 75 rpm with 4 deg, so timing and rpm chase each other. Halve the small/medium steps;
#     keep the big ones (-400 rpm: +10, +300 rpm: -5) so stall protection and the overshoot pull-down stay.
set_array('cl_idle_timing_advance_deltas', [10.0, 3.0, 1.5, 0.5, -0.5, -1.5, -3.0, -5.0])

# 24. Duty/steps aliasing fix (12-01 17:25 CurrentTune.msq from the car): the INI defines pwmidle_dp_adder (%) and
#     pwmidle_dp_adder_steps at the SAME byte (375), likewise pwmidle_cl_initialvalues_duties/_steps (940). TunerStudio writes the
#     _steps twin after the duty one, so the car still held dashpot 3.136 % = 8 steps (the unchanged _steps value) and the stock
#     initial-value table: steps 14 and 22 never reached the ECU. The valve duty after a release (42.3 % at MAT 60 -> 34.1 % at MAT 81)
#     was just the stock table falling with MAT, and releases with duty < steady idle (37-41 %) dipped to 730-917 rpm.
#     Write the twin consistently so the dashpot of step 22 (12.544 % = 32 steps) is finally loaded.
set_scalar('pwmidle_dp_adder_steps', '32.0')

# 25. Afterstart enrichment, 125/150 F bins (12-01 six restarts at CLT 136-149 F, 17:12-17:34): measured AFR / target
#     0-2 s after firing 0.90-0.94 (rich, from the cranking fuel), 2-4 s 0.97-1.04, 4-7 s 1.01-1.12 (median 1.05; AFR 15-16.8 at
#     the 17:34 start), 7-12 s 1.01-1.13. Same lean-when-ASE-fades pattern as step 9 at 175+ F, so the same fix: slightly more %
#     and a longer taper (34 % over 250/230 cycles -> 38 % over 330). Predicted 4-7 s factor about 1.01, first 2 s about 0.89.
pct = get_array('asePctTable'); cnt = get_array('aseCntTable'); ax = get_array('temp_table_p5')
for temp in (125.0, 150.0):
    k = ax.index(temp); pct[k] = 38; cnt[k] = 330
set_array('asePctTable', pct); set_array('aseCntTable', cnt)

# 26. Spark advance, 70-80 kPa rows (12-01: The owner asked to advance timing where possible; knock input disabled, he listens).
#     Full throttle at 6,000 ft is about 80 kPa, where the AMP table is 28.8 deg at 2600 rpm rising to 32.6 at 6000 against
#     33.7-34.7 at 50 kPa. Altitude gives less back pressure and residual, so a little more is reasonable; keep it small and
#     below the row above. +1.0 / +1.5 / +2.0 deg at 70 / 75 / 80 kPa from 2600 rpm up (+1.0 at 80 kPa, 1200-2000 rpm).
adv = get_array('advanceTable1'); sr = get_array('srpm_table1'); sm = get_array('smap_table1')
for kpa, add in ((70.0, 1.0), (75.0, 1.5), (80.0, 2.0)):
    r = sm.index(kpa); rup = sm.index({70.0: 65.0, 75.0: 70.0, 80.0: 75.0}[kpa])
    for j, rpm in enumerate(sr):
        if rpm < 2600.0 and not (kpa == 80.0 and 1200.0 <= rpm <= 2000.0): continue
        a_ = add if rpm >= 2600.0 else 1.0
        k = r*16 + j
        adv[k] = round(min(adv[k] + a_, adv[rup*16 + j] - (0.3 if kpa == 70.0 else 0.5)), 1)
set_array('advanceTable1', adv)

# 27. VE, loaded cells, from the first road drive (12-02 11:25, CLT 53 -> 187 F, MAT 52-55 F, baro 80 kPa; the owner: "bad power across the board").
#     Measured AFR / target x EGO/100 on the step-26 table, per cell with bilinear weights (tools/vedrive.py; accel enrichment, fast
#     throttle, TPS < 3 and MAP < 45 excluded): 70 kPa 1.03-1.11, 80 kPa 1.05 (1400 rpm), 1.08 (2000), 1.06 (2600), 1.07 (3100), 1.10 (3700),
#     1.115 (4300), 1.175 (4900), 1.21 (5400). Full-throttle AFR 13.4-14.8 against 12.8-12.9. Warm (CLT 175-200) 1.074 vs 1.116 cold at
#     80 kPa / 2-4k rpm, so it is a load/rpm error, not warm-up. The lean error growing with rpm may also be fuel pressure sagging at
#     high flow; that is unmeasured (no gauge), the VE correction is right either way. Cells with data get the measured factor
#     (capped at 1.21); 6000-7500 rpm at 80 kPa and 4900-7500 at 70 kPa have no data and take an extrapolated, smaller value.
VE27 = {(60.0, 2000.0): 1.04, (60.0, 3700.0): 1.07, (70.0, 2000.0): 1.065, (70.0, 2600.0): 1.03, (70.0, 3100.0): 1.03, (70.0, 3700.0): 1.09,
        (70.0, 4300.0): 1.11, (80.0, 1400.0): 1.05, (80.0, 2000.0): 1.08, (80.0, 2600.0): 1.06, (80.0, 3100.0): 1.07, (80.0, 3700.0): 1.10,
        (80.0, 4300.0): 1.115, (80.0, 4900.0): 1.175, (80.0, 5400.0): 1.21}
VE27X = {(80.0, 6000.0): 1.15, (80.0, 6500.0): 1.15, (80.0, 7000.0): 1.15, (80.0, 7200.0): 1.15, (80.0, 7500.0): 1.15,
         (70.0, 4900.0): 1.12, (70.0, 5400.0): 1.12, (70.0, 6000.0): 1.10, (70.0, 6500.0): 1.10, (70.0, 7000.0): 1.10, (70.0, 7200.0): 1.10, (70.0, 7500.0): 1.10}
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for (kpa, rpm), f in list(VE27.items()) + list(VE27X.items()):
    k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] * f, 1)
for rpm in fr:                                       # 90 and 100 kPa rows never below the 80 kPa row (MAP 80-82 interpolates into the 90 row)
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 28. VE, idle-region cells 45-80 kPa x 700-1200 rpm (12-02 14:39 and 16:34 stationary logs + 12-01 17:03 -> 12-02 logs, CLT >= 90 F, ASE
#     over, closed throttle, 13 logs): lean as MAP rises at idle rpm. Per bin (mixture / target, n): 1000 rpm 45 kPa 0.99 (1729), 50 kPa 0.98
#     (2326), 55 kPa 1.01 (1055), 60 kPa 1.08 (26), 65 kPa 1.21 (29); 1150 rpm 55 kPa 1.03, 60 kPa 1.11 (146); 850 rpm 40/45/50/55/60/65 kPa
#     1.23/1.16/1.10/1.07/1.15/1.24; 700 rpm 1.13-1.19. Steady idle (45-50 kPa, 1000 rpm) is right and is not touched. The table is flat or
#     falling with load there (700 rpm: 68.0 at 50 kPa, 62.3 at 60, 63.4 at 70; 1200 rpm: 73.4, 71.1, 72.7), so every MAP rebound (after
#     each lift-off, each start) leans out to 16-18 AFR for 1-3 s: the lift-off lean spikes (1.13-1.22) and the sag after the start (783 rpm at
#     44 s on 14:39, 984 at 16.7 s on 16:34). Fix: raise the 60 and 70 kPa rows at 700/900/1200 rpm, make VE rise with load there, keep 80 kPa
#     above 70 (unmeasured; row 90/100 stay >= row below). 45/50 kPa rows only at 700 rpm. Deliberately moderate: 65 kPa measured 1.21-1.24
#     and is only corrected to about 1.10 (the 70 kPa row also serves roll-ons, which step 20 measured about right at 1200 rpm), and the
#     80 kPa row at 900/1200 rpm is raised only as far as monotonic order requires (the rich side at WOT from idle, safe).
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
VE28 = {(45.0, 700.0): 1.08, (50.0, 700.0): 1.08, (60.0, 700.0): 1.12, (60.0, 900.0): 1.09, (60.0, 1200.0): 1.10,
        (70.0, 700.0): 1.12, (70.0, 900.0): 1.15, (70.0, 1200.0): 1.10}
for (kpa, rpm), f in VE28.items():
    k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] * f, 1)
for rpm in (700.0, 900.0, 1200.0):                   # VE rises with load through 50 -> 60 -> 70 -> 80 kPa at these speeds
    for lo, hi, gap in ((50.0, 60.0, 0.5), (60.0, 70.0, 1.5), (70.0, 80.0, 1.5)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl] + gap: ve[kh] = round(ve[kl] + gap, 1)
for rpm in fr:                                       # 90 and 100 kPa rows never below the row under
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 29. VE, full throttle at 80 kPa, 3100-4900 rpm (12-13 drive logs 15:27 and 15:52, 91 octane, MAT 44-72 F, knock retard 0, spark 30-31 deg):
#     the wideband read 8.6-11.6 AFR against a 12.8-12.9 target, fuel factor (EGO divided out, first 0.5 s after tip-in skipped, pullcheck.py)
#     0.796 / 0.816 / 0.812 / 0.838 at 3100 / 3700 / 4300 / 4900 rpm in the first log and 0.793 / 0.827 at 3100 / 3700 in the second, i.e.
#     17-20 % rich in both. Moved by the usual 10 % cap per step (VE x 0.90), not the full amount, so the next pass checks it. Only the
#     80 kPa row is touched: no other row has a measured pull. Rows 90/100 kPa stay at or above the row under (VE only gets lower here).
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for rpm in (3100.0, 3700.0, 4300.0, 4900.0):
    k = fm.index(80.0)*16 + fr.index(rpm); ve[k] = round(ve[k] * 0.90, 1)
set_array('veTable1', ve)

# 30. VE, light-load cells 25-40 kPa (12-13 drive logs 15:27 and 15:52, tools/veweighted.py: warm CLT > 165 F, no warm-up or accel
#     enrichment, steady rpm and MAP, wideband lag-shifted, EGO divided out, IQR < 0.08). Since the coils were replaced (12-13) the engine
#     idles at 31-34 kPa instead of 43-57, and the idle and light-load cells, set while it ran badly, are now 8-25 % rich:
#     mixture / target 0.904 (30 kPa 900 rpm, weight 3039), 0.913 (35 kPa 900), 0.903 (30 kPa 1200), 0.911 (35 kPa 1200), 0.871-0.919 (30 kPa
#     2000-3100), 0.855-0.928 (25 kPa 2000-3700), 0.785 (35 kPa 2000), 0.753 (40 kPa 2000). The ECU's EGO was already pulling 4-8 % out
#     at idle (EGO 92-105). The tool's cap is 8 % per step, so every cell with a factor below 0.92 moves by x 0.92 (30 kPa 2600 moves by its
#     own 0.919). The 80 kPa 3100 cell is covered by step 29 and left out here. Warm-up enrichment (WUE) is NOT changed: the cold start
#     measured 0.78-0.84, about what WUE 126-163 % predicts plus these rich cells; the next cold log shows what is left.
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
VE30 = {(25.0, 2000.0): 0.928, (25.0, 2600.0): 0.92, (25.0, 3100.0): 0.92, (25.0, 3700.0): 0.92,
        (30.0, 900.0): 0.92, (30.0, 1200.0): 0.92, (30.0, 2000.0): 0.92, (30.0, 2600.0): 0.919, (30.0, 3100.0): 0.92,
        (35.0, 900.0): 0.92, (35.0, 1200.0): 0.92, (35.0, 2000.0): 0.92, (40.0, 2000.0): 0.92}
for (kpa, rpm), f in VE30.items():
    k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] * f, 1)
set_array('veTable1', ve)

# 31. VE, full throttle second pass (12-13 16:14 drive log, step-29/30 tune running: VE1 at 3555 rpm / 78 kPa read 86.9, matching step 29's
#     87.1; 10 pulls, rpm to 6,499, 91 octane, MAT 62-95 F, knock retard 0, spark 31-33 deg): tools/pullcheck.py fuel factor still 0.83-0.93
#     (7-17 % rich; AFR 9.3-13.0 against 12.7-13.1, EGO 95-99). 80 kPa: 2600 0.830 (w 7.5), 3100 0.852 (15.9), 3700 0.879 (19.8),
#     4300 0.902 (57.0), 4900 0.929 (72.5), 5400 0.902 (54.9), 6000 0.894 (44.5), 6500 0.893 (8.9); 70 kPa: 4900 0.928 (5.4), 5400 0.901
#     (6.8), 6000 0.892 (6.8). Same cap as step 29: VE x max(0.90, factor). The 2600-3700 cells were measured 0.79-0.83 on the 12-13 15:27
#     and 15:52 logs, so step 29's 0.90 plus this one lands where they measured. Rows 90/100 kPa kept at or above the row under.
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
VE31 = {(80.0, 2600.0): 0.90, (80.0, 3100.0): 0.90, (80.0, 3700.0): 0.90, (80.0, 4300.0): 0.902, (80.0, 4900.0): 0.929,
        (80.0, 5400.0): 0.902, (80.0, 6000.0): 0.90, (80.0, 6500.0): 0.90,
        (70.0, 4900.0): 0.928, (70.0, 5400.0): 0.901, (70.0, 6000.0): 0.90}
for (kpa, rpm), f in VE31.items():
    k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] * f, 1)
for rpm in fr:
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 32. Idle valve position at throttle release, partial undo of step 22 (12-13 16:14 drive log; the owner: "idle stayed high when the clutch is in
#     at idle, then normalizes"). Rolling below about 40 mph with the throttle shut and the clutch in, the ECU is not in the idle state
#     until VSS < 4.9 mph (step 13), so the valve is held at its release position, 43 % at CLT 185 F, and rpm hangs at 1450-1650 (8 idle-state
#     onsets, 1439-1639 rpm at onset, then 2.5-3.5 s to fall to 1000-1050); steady warm idle needs only 34-36 % now that the engine runs
#     right (it needed 38-41 % when step 22 was made on 12-01 with the bad coils). Step 22 raised the adder 7.84 -> 12.544 % (+4.7). Halving
#     that: 12.544 -> 10.192 % (26 steps of 0.392), release position about 2.4 % lower, expected hang about 150 rpm lower. Deliberately
#     half, not the full 4.7: on 12-01 a release position under steady-need gave sags to -187 rpm (worst 609), and the stationary 12-13 releases
#     already undershoot 52-72 rpm (878 and 899 rpm against 950). Watch the next log for release undershoot below 850.
set_scalar('pwmidle_dp_adder', '10.192')
set_scalar('pwmidle_dp_adder_steps', '26.0')    # same byte as the percent (step 24): 26 x 0.392 = 10.192

# 33. Undo step 30 at the four idle cells (30 and 35 kPa x 900 and 1200 rpm). The owner 12-13 16:36: "still stumbling start" and the 16:36
#     log (two hot starts, CLT 190 and 186 F, both fired within 0.6 s) shows where: after the flare the MAP dips to 27 kPa then settles at
#     33 and the mixture swings from 0.66-0.74 of target (rich, first 2 s) to 1.13 lean at 4-7 s after the fire (AFR 16.5), idle rpm
#     sagging 1391 -> 1009. Same 4-7 s lean hump in the 16:14 hot start on the step-30 tune (1.12); the 15:52 hot start on the 12-02h tune
#     was 0.96 (no hump, min rpm 975). The EGO does not act for about 30 s after a fire (it moved off 100 at 29.8 and 29.9 s in the earlier
#     hot starts), so the cut that looked right in the EGO-divided steady idle numbers (step 30, EGO 92-97) is a lean start. Idle with
#     EGO on read 14.0 AFR (target 14.5) on 12-02h, so these cells go back to the 12-02h values. The other nine step-30 cells (25 kPa 2000-3700,
#     30 kPa 2000/2600/3100, 35 kPa 2000, 40 kPa 2000) stay: they are off idle and measured 0.75-0.93 of target.
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for kpa, rpm in ((30.0, 900.0), (30.0, 1200.0), (35.0, 900.0), (35.0, 1200.0)):
    k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] / 0.92, 1)
set_array('veTable1', ve)

# 34. Start flare and the roll-to-stop idle hang (The owner 12-13 16:44: "start was still a bit off and idle after stop is still high").
#     16:44 log, step-33 tune, three hot starts (CLT 185-190 F): rpm peaks 1423 / 1572 / 1805, 1420-1528 rpm at 2 s, 1177-1257 at 4 s, then
#     1075-1080 at 8 s and about 990-1000 at 12 s; the 12-02h hot start (15:52) peaked 1373. The idle valve is at 49-50 % at the fire and
#     falls to 36-37 % over 8 s while steady warm idle needs 33-34 %, and the MAP falls to 25-27 kPa in the flare, which is also where the
#     4-7 s lean hump (AFR/target 1.08-1.10) sits. About 55 rpm per valve %. (a) Cranking valve duty at the 170 and 220 F bins lowered by
#     about 4 points (47.824 -> 43.904 and 41.944 -> 38.024, steps 122 -> 112 and 107 -> 97; at 186 F the valve starts about 3.9 points
#     lower, flare about 200 rpm lower). Only the two hot bins; the cold bins are untouched. (b) Dashpot adder 10.192 -> 7.84 % (20 steps),
#     the value from before step 22: step 32 moved the release position from 43 to about 40 %, the 16:44 log still shows 40-44 % at the
#     roll-to-stop onsets and 1300-1450 rpm held until the idle state starts below 4.9 mph; steady need is 33-36 %. 7.84 puts the release
#     about 4-5 points above the steady need instead of 7-8. Step 22's 12-01 reasoning (release 36.1 vs a steady need of 38.4) was made with the
#     bad coils; with the engine right the steady need is 33-36 %. Check next log: idle undershoot at releases (under 850 rpm is too far).
set_array('pwmidle_crank_dutyorsteps_duty', [62.72, 54.88, 43.904, 38.024])
set_array('pwmidle_crank_dutyorsteps_steps', [160.0, 140.0, 112.0, 97.0])
set_scalar('pwmidle_dp_adder', '7.84')
set_scalar('pwmidle_dp_adder_steps', '20.0')

# 35. Fuel right after the fire, 700 rpm column only (The owner 12-13 17:20: "cranking from started is still not as confident as the stock ecu").
#     Eight hot starts in the 12-13 logs (15:52, 16:36 x2, 16:44 x3, 17:20 x2; CLT 172-190 F). The engine fires 0.53-0.73 s into cranking, then
#     the ECU leaves cranking (dwell 9.3 -> 4.6 ms) and rpm sits at 480-560 for about 0.3 s before it builds. The wideband (AFR/target, EGO
#     100 = not acting yet) reads 0.79 of target in the first 1 s (which the 27-29 % ASE alone explains: 1/1.27) and 0.66 at 1.0-1.8 s when
#     rpm is 600-1200 and MAP 70-50 kPa, so about 16 % richer than ASE explains, in all eight starts. Only the 700 rpm column at 60, 70 and
#     80 kPa is cut, x 0.85: those cells see rpm under about 900 with MAP over 60, which only a start or a stall produces (a roll-on from idle
#     starts at 950+ rpm, so its weight on the 900 column is untouched). The 900 and 1200 columns are NOT touched: roll-ons from idle run there.
#     Measured but left alone: spark is held at the idle-advance clamp (idleadvance_curve ends at 12 deg for loads over 35 kPa) from the fire until MAP falls under 35
#     kPa, 1.5-1.7 s later, while the table asks 11.5-21 deg; the curve has no point above 35 kPa so it cannot be fixed without moving idle advance.
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for kpa in (60.0, 70.0, 80.0):
    k = fm.index(kpa)*16 + fr.index(700.0); ve[k] = round(ve[k] * 0.85, 1)
set_array('veTable1', ve)

# 36. crankingRPM 300 -> 400 (AMP's own base value; the 11-28 source had 300). The owner 12-13: "treat the start issue as a bug". Every start in
#     all logs 11-22..12-13 (150 cranks): the ECU leaves cranking mode at the first sample over crankingRPM, i.e. on the first fire. After the
#     coil fix the only two starts that died (16:14, CLT 186 and 185 F, 40.8 s and 48.3 s) left cranking at 388 and 376 rpm, a single weak
#     fire that did not hold: the ECU dropped to ASE (PW 10.1 -> 8.8 ms, dwell 9.3 -> 4.5 ms, spark 10 -> 12), rpm fell to 257-263 and the engine
#     died (lost sync 31). Every start that left cranking at 420 rpm or more (all hot starts since, 40 of them) held. Also died at a first
#     rpm under 400: 11-29 11:09 (354), 12-02 12:08 (368); lived under 400: seven (312-394), all with a rise to 400+ within 0.2 s. With 400 the
#     ECU stays on the full cranking pulse, dwell and 10 deg spark until the engine really passes 400 rpm, and falls back to them if it dips.
#     Idle (950) is far above 400, so nothing changes once running; a start that was fine rises through 400 about 0.05 s later.
set_scalar('crankingRPM', '400.0')

# 37. Rich cells in the start path (The owner 12-14: "we are working on startup, fix it"; 12-14 10:45 log, tune 14a). Both hot starts run
#     AFR 9.3-10.1 against 14.2-14.7 target (0.65-0.70, about 13 % richer than the 28 % ASE explains) from 1.3 to 1.9 s after the fire,
#     while rpm passes 855-1678 and MAP 72-35 kPa; the flare then peaks at 1759 / 1774 rpm. The cells it crosses are 45-80 kPa x 1200 and
#     1400 rpm. Measured directly in warm steady and neutral-blip data (EGO divided out, 12-13 and 12-14 logs, CLT 165+, t>120 s, wideband
#     lag 3 samples): 60 kPa 1200 0.80 (n=38), 60 kPa 1400 0.80 (n=40), 70 kPa 1200 0.80 (n=26), 70 kPa 1400 0.77-0.81 (n=71), 80 kPa 1200
#     0.77 (n=8), 80 kPa 1400 0.72 (n=10), 50 kPa 1200 0.76 (n=17), 50 kPa 1400 0.77 (n=31), 45 kPa 1400 0.77 (n=41); with and without
#     accel enrichment active. Steps 27 and 28 raised these same cells 9-28 % from the 12-01/12-02 logs run with the bad coils (misfires
#     read lean); with both coils replaced they read 20-28 % rich. Cut 10 % (the usual cap) at 45, 50, 60, 70 and 80 kPa x 1200 and 1400 rpm;
#     further trim only after the next logs. Rows 90 and 100 kPa unchanged (they stay at or above 80 kPa). The 900 rpm column is not touched
#     (n 8 at 60 kPa, 0.90) and neither are the 700 rpm column (step 35) or any idle cell (30/35 kPa).
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for kpa in (45.0, 50.0, 60.0, 70.0, 80.0):
    for rpm in (1200.0, 1400.0):
        k = fm.index(kpa)*16 + fr.index(rpm); ve[k] = round(ve[k] * 0.90, 1)
for rpm in (1200.0, 1400.0):
    for lo, hi in ((80.0, 90.0), (90.0, 100.0)):
        kl, kh = fm.index(lo)*16 + fr.index(rpm), fm.index(hi)*16 + fr.index(rpm)
        if ve[kh] < ve[kl]: ve[kh] = ve[kl]
set_array('veTable1', ve)

# 38. Hot cranking valve position lowered 5 points more (The owner 12-14 11:02: "closer, but not there yet. Also the IACV seems to be making a high pitch
#     sound after startup for a few seconds"). 11:02 log (tune 14b, CLT 157 F): the valve starts at 50 % and takes 14 s to come down to 26 % while
#     rpm sits 640 above target at 2.6 s (1590 vs 1169 target) and 420 above at 4.7 s; duty is above 40 % for the first 6.7 s, above 33 % for 8.7 s.
#     That is the window of the sound. 10:45 log: same, hot flares 1759 and 1774 rpm at CLT 160 and 172 F, over the 1600 gate. Steady warm idle
#     takes only 22-30 % duty (median per log 22.3-29.8, n=240-4117, CLT 165+, 12-13 and 12-14 logs); step 34 assumed 33-36 %. The IACV sound was
#     also heard on the stock ECU (12-05 notes), so it follows the valve being wide open, not an MS3 setting. Only the 170 and 220 F bins again:
#     43.904 -> 38.808 % (112 -> 99 steps) and 38.024 -> 32.928 % (97 -> 84 steps), 13 steps of 0.392 each; at 157 F that is about 4 points lower.
#     Cold bins untouched. Risk to watch: a hot start that dies at the handover (valve air); check startcheck S2/S3 on every start.
set_array('pwmidle_crank_dutyorsteps_duty', [62.72, 54.88, 38.808, 32.928])
set_array('pwmidle_crank_dutyorsteps_steps', [160.0, 140.0, 99.0, 84.0])

# 39. VE cells from the owner's TunerStudio VE Analyze run (12-14 11:25 drive, tune file saved 11:37:56 with the autotune applied live; only veTable1
#     differs from 14c, 68 cells). Taken: the 30-70 kPa rows (42 cells, 0.2-15 % lower, mostly idle/cruise 30-35 kPa x 900-3100 rpm), which agree with
#     my own steady-state finding (25-40 kPa x 2000-3100 and 45-80 kPa x 1200-1400 running 8-25 % rich) and with the 11:25 log's EGO at 97-100 %.
#     Left out: the 15 and 25 kPa rows (closed-throttle coast, wideband unreliable there), the 80 kPa row (full throttle here; 3100 rpm went 76.3 -> 72.4
#     under a dip, no knock monitoring) and the 90 kPa row. Each old value is asserted so a changed base is caught.
ve = get_array('veTable1'); fr = get_array('frpm_table1'); fm = get_array('fmap_table1')
for kpa, rpm, old, new in (
    (30.0, 900.0, 46.5, 44.5),
    (30.0, 1200.0, 50.0, 45.0),
    (30.0, 1400.0, 52.0, 47.6),
    (30.0, 2000.0, 51.4, 46.9),
    (30.0, 2600.0, 48.7, 47.6),
    (30.0, 3100.0, 53.4, 48.8),
    (30.0, 3700.0, 51.0, 49.7),
    (35.0, 900.0, 51.3, 45.4),
    (35.0, 1200.0, 54.6, 46.4),
    (35.0, 1400.0, 55.3, 50.7),
    (35.0, 2000.0, 65.4, 58.0),
    (35.0, 2600.0, 70.5, 59.9),
    (35.0, 3100.0, 63.6, 56.8),
    (35.0, 3700.0, 54.1, 53.4),
    (40.0, 900.0, 63.5, 62.4),
    (40.0, 1200.0, 65.7, 64.2),
    (40.0, 1400.0, 67.0, 62.5),
    (40.0, 2000.0, 72.5, 68.8),
    (40.0, 2600.0, 80.4, 72.9),
    (40.0, 3100.0, 71.3, 67.6),
    (40.0, 3700.0, 59.1, 58.5),
    (45.0, 1200.0, 64.5, 62.4),
    (45.0, 1400.0, 63.9, 61.6),
    (45.0, 2000.0, 77.8, 75.2),
    (45.0, 2600.0, 78.7, 77.0),
    (45.0, 3100.0, 72.8, 69.9),
    (45.0, 3700.0, 58.6, 58.5),
    (50.0, 900.0, 70.5, 69.7),
    (50.0, 1200.0, 66.1, 62.1),
    (50.0, 1400.0, 65.7, 63.8),
    (50.0, 2000.0, 72.8, 72.0),
    (50.0, 3100.0, 72.6, 71.8),
    (60.0, 700.0, 62.8, 62.6),
    (60.0, 900.0, 77.1, 71.0),
    (60.0, 1200.0, 70.4, 67.1),
    (60.0, 1400.0, 64.5, 64.6),
    (60.0, 2000.0, 80.8, 79.7),
    (70.0, 700.0, 64.1, 65.1),
    (70.0, 900.0, 78.6, 75.1),
    (70.0, 1200.0, 72.0, 72.1),
    (70.0, 1400.0, 72.4, 73.5),
    (70.0, 2000.0, 90.3, 89.8)):
    k = fm.index(kpa)*16 + fr.index(rpm)
    assert abs(ve[k] - old) < 1e-9, (kpa, rpm, ve[k], old)
    ve[k] = new
set_array('veTable1', ve)

# 40. Spark timing for 91 octane (the owner 12-14: "ensure timing is set for 91 octane"). Knock monitoring is still off (`knk_option`
#     Disabled, B4), so nothing above the AMP base calibration is proven at full throttle. Steps 21/26 (12-01, ear only, "advance where possible")
#     put the 80 kPa row (full throttle at 6,000 ft) 0.2-2.0 deg above AMP and the 70/75 kPa rows above 2600 rpm up to 0.5 deg above AMP.
#     Those cells go back to the AMP base value (only where they are above it; nothing is raised). The 40-75 kPa low-rpm drivability advance
#     of steps 18/19/21 stays (light to moderate load, 950-2000 rpm, tested by the owner). Also a heat guard: MAT retard starts at 200 F in the
#     AMP/source table, which never acts for a naturally aspirated car on a hot day; now 0/1/2/3/4/6 deg at 110/130/150/170/190/210 F air
#     (the December logs never exceed 66 F MAT, so winter running is unchanged). 97 octane stays parked.
ad = get_array('advanceTable1'); sm = get_array('smap_table1'); sr = get_array('srpm_table1')
for kpa, rpm, old, new in (
    (70.0, 2600.0, 31.8, 31.4),
    (70.0, 3100.0, 31.9, 31.4),
    (70.0, 3700.0, 32.2, 31.9),
    (70.0, 4300.0, 32.6, 32.4),
    (70.0, 4900.0, 32.9, 32.8),
    (75.0, 2600.0, 31.3, 30.7),
    (75.0, 3100.0, 31.4, 30.6),
    (75.0, 3700.0, 31.7, 31.2),
    (75.0, 4300.0, 32.1, 31.8),
    (80.0, 1200.0, 14.6, 13.6),
    (80.0, 1500.0, 17.5, 16.5),
    (80.0, 2000.0, 23.1, 22.1),
    (80.0, 2600.0, 30.8, 28.8),
    (80.0, 3100.0, 30.9, 28.9),
    (80.0, 3700.0, 31.2, 29.6),
    (80.0, 4300.0, 31.6, 30.2),
    (80.0, 4900.0, 31.9, 31.0),
    (80.0, 5400.0, 32.6, 32.4),
    (80.0, 6000.0, 32.7, 32.6),
    (80.0, 6500.0, 32.7, 32.6),
    (80.0, 7000.0, 32.8, 32.6),
    (80.0, 7200.0, 32.8, 32.6),
    (80.0, 7500.0, 32.9, 32.7)):
    k = sm.index(kpa)*16 + sr.index(rpm)
    assert abs(ad[k] - old) < 1e-9, (kpa, rpm, ad[k], old)
    ad[k] = new
set_array('advanceTable1', ad)
set_array('matTemps', [110.0, 130.0, 150.0, 170.0, 190.0, 210.0])
set_array('matRetard', [0.0, 1.0, 2.0, 3.0, 4.0, 6.0])

# 41. Idle initial-value table looked up by coolant, not intake air (EXPERIMENT for B5, the idle that stays high until the car stops; the owner 12-14).
#     12-14 14:54 log (tune 14d): with the throttle closed and the car above 6 mph the idle valve sits at 43-47 % (median 46.6, n=11,591) against
#     24 % at a stop, about 55 rpm per % = 1,200 rpm of extra air, and falls only once the idle state starts below 4.9 mph. That coast duty
#     tracks intake air temperature: 47.4 % at MAT 40-45 F, 46.6 at 45-50, 45.1 at 50-55, 43.9 at 55-60, 43.1 at 60-65 F (CLT 160-198 F all along).
#     The table is `pwmidle_cl_initialvalues_duties` (AMP default option "Use MAT", axis 20/50/80/110/140 F): December air of 40-66 F picks the
#     cold-engine rows for a hot engine. "Use CLT" makes a warm engine use the warm (140 F) row: 18.4 / 23.1 / 29.0 / 33.7 / 38.0 % at 800-1300 rpm,
#     matching the 24 % steady idle need. Table values are untouched. Cold starts are unchanged (air and coolant agree). Risk: a hot start or
#     restart with less valve air; check startcheck S2/S3 on every start. Revert: set the option back to "Use MAT".
set_scalar('pwmidle_cl_opts_initval_clt', '"Use CLT"')

# 42. PARKED START TEST A (env NB2_ALTCRANK=1; tune 14g was built with it): cranking fuel on every tach event (`altcrank` "Every event").
#     The ECU is expected to halve each cranking pulse (manual: alternate events = "twice the pulsewidth"), so total cranking fuel stays the same.
#     Not proven on this car. Parked 12-15 in favour of step 44, which acts on the same first second with a known amount.
import os
if os.environ.get('NB2_ALTCRANK') == '1':
    set_scalar('altcrank', '"Every event"')

# 43. PARKED START TEST B (env NB2_BATCH_OFF=1; tune 14h was built with 42 and 43): no batch fire during cranking (sequential from the first crank).
#     Risk: slower/harder start before cam sync. Parked 12-15 in favour of step 44.
if os.environ.get('NB2_BATCH_OFF') == '1':
    set_scalar('feature7_batchcrank', '"Off"')

# 44. B2 start stumble: hot/warm cranking fuel x 0.80 (crankPctTable 100-225 F; 0-75 F unchanged). The owner 12-15: "finish the start issue".
#     Tooth logs (12-13 16:36, 12-14 11:11 two starts): per 180 deg firing event the stumble is 4-6 MISSING fires in the first 12 events after the
#     first fire (e.g. +220, +1, +114, -12, +75, -32, -18, +80, +66 ... rpm per event), on different cylinders each start (follows the order after the
#     fire, not a cylinder or coil pair), then every event fires. The 68 F start (12-13 15:22) missed one and then fired every event.
#     Mixture in that window: AFR 9.3-10.4 on warm/hot starts vs 11.5-12 on the clean 68 F start, so the misses are rich (too much fuel to burn at
#     450-600 rpm). The events right after the fire burn fuel delivered during cranking.
#     Cranking PW in 41 logged cranks (CLT 37-190 F) = 0.5 x taper (about 1.17) x crankPctTable x reqFuel + about 1.3 ms dead time
#     (ratio 0.63-0.69 to crankPct x reqFuel). No barometer term: AMP's table is a sea-level table, and at 6,000 ft (baro 80 kPa)
#     the same pulse is 1/0.80 = 25 % richer against the air the engine takes in. x 0.80 is that altitude correction; the hot end becomes 100 %,
#     the manual's "near 100 % when hot". Cold bins stay until a true cold start is logged (B1).
#     Expected on the car: hot cranking PW at 185 F about 8.2 ms (was 9.9-10.2); fire still within 1.0 s; missing fires in the first 12 events <= 1;
#     AFR 0.3-1.0 s after the fire 11 or leaner. Does not touch ASE, so the 4-7 s lean fix of steps 9/25 stays.
#     Risk: slower hot fire (S1). Revert: crankPctTable 100-225 F back to 235/201/177/154/135/125.
_cp = get_array('crankPctTable')
assert _cp == [386.0, 361.0, 325.0, 280.0, 235.0, 201.0, 177.0, 154.0, 135.0, 125.0], _cp
set_array('crankPctTable', _cp[:4] + [188.0, 161.0, 142.0, 123.0, 108.0, 100.0])

# 45. B2 start, second part: VE 900 and 1200 rpm columns at 50-80 kPa (8 cells), the cells a hot start crosses 0.1-0.6 s after the fire
#     (rpm 450-1100, MAP 80 -> 60). 15a starts 12-14 21:00 / 21:14 (tooth log 21:14:40): misses in the first 12 events 1 and 3 (was 4-6), but AFR
#     0.4-0.9 s after the fire still 9.7-10.2. Logged VE1 x (AFR / target x total correction), CLT > 140 F, 8 logs 12-14 (tunes 14a-15a), weighted per
#     cell: the engine needs VE about 58-62 everywhere in 50-80 kPa x 900-1400 rpm, the same in the first 1.5 s after a fire and > 5 s after it, so it is
#     not cranking-fuel carry-over. Table: 900 col 69.7/71.0/75.1/80.1 (a bump from step 28's bad-coil data: AMP 57.1/63.5/65.8/68.5; 700 col 62.6-65.4),
#     1200 col 62.1/67.1/72.1/73.4. Needed/table 0.77-0.88 (50 kPa 1200: 0.94). Each cell x max(0.90, needed/table): the 10 % cap, so still a little rich.
#     700 column (step 35) and 80 kPa 700 (factor 1.02) untouched; 1400 column (roll-ons, B11) left for later. Fuel still rises with MAP in every column (VE x MAP).
#     Roll-ons from idle cross these cells too: they run rich now (tip-in minimum AFR median 10.6 on 12-14 14:54), so they stay rich, less so.
#     Revert: the old values below.
_ve = get_array('veTable1')
_c45 = {(6, 1): (69.7, 0.90), (6, 2): (62.1, 0.94), (7, 1): (71.0, 0.90), (7, 2): (67.1, 0.90),
        (8, 1): (75.1, 0.90), (8, 2): (72.1, 0.90), (9, 1): (80.1, 0.90), (9, 2): (73.4, 0.90)}
for (_r, _c), (_old, _f) in _c45.items():
    assert abs(_ve[_r * 16 + _c] - _old) < 0.05, (_r, _c, _ve[_r * 16 + _c])
    _ve[_r * 16 + _c] = round(_old * _f, 1)
set_array('veTable1', _ve)

# 46. B2 start, the first event after the fire: spark timing prediction off. `use_prediction` "1st Deriv Prediction" -> "No Prediction".
#     12-14 logs (10:45 to 21:24, 19 starts, tunes 14a-15b): the logged 'Timing err' ("accuracy of timing prediction", INI timing_err, %)
#     sits at 33-40 % through cranking, is 71-95 % or at the channel's +-127 % limit in the sample at the fire on 16 starts (46 % on one, 12 % on
#     the 14:54 start whose jump spread over 3 samples, 13 % on a gentle 336 -> 443 fire), 43-48 % (or 3-7 %) in the next, and 0 at idle (median 0,
#     n=24,986). At the fire rpm jumps 234 -> 441 in one 180 deg event (+88 %); the next
#     event is 427-449 (flat). A derivative predictor that carries that +88 % forward expects about 830 rpm, i.e. the actual interval is about
#     1.9x the predicted one (+90 %, the logged figure), so that spark lands well away from where it was scheduled. Tooth logs: event 1
#     after the fire loses rpm on every start (21:14 -22/-4, 21:24 -16/-4, 12-14 11:11 and 12-13 16:36 too), before and after the fuel
#     changes of steps 44/45, so it is not fuel. With no prediction the ECU uses the last interval, which for event 1 is within 3 %.
#     Normal running: at 3000 rpm and 3000 rpm/s the change per event is about 1 %, so dropping prediction costs about 1 deg at most there.
#     The manual calls 1st Deriv the normal setting; AMP uses it. EXPERIMENT. Check: Timing err at the fire small, tooth-log event 1 positive.
#     Revert: "1st Deriv Prediction".
set_scalar('use_prediction', '"No Prediction"')

# 47. Idle VE (the owner 12-14 21:24: "afr readings a bit lean maybe at idle"), and step 45's 50 kPa x 1200 cell.
#     21:24 log (15b): 10-30 s after the starts AFR 15.2-15.6 vs 14.5 (EGO off), then EGO adds 3.6-4.2 % and holds 14.5. Needed VE at idle
#     (30-35 kPa, 900-1050 rpm, CLT > 140, > 8 s after the fire) = VE1 x AFR/target x warm-up cor x EGO, per log: 45.0, 48.3, 47.2, 47.1, 44.9,
#     45.5, 46.0, 47.9, 47.1 (median 47.1) vs 44.9-45.2 on the step-39 cells (14d on: 2-6 % lean; the step-33 values before were 3-9 % rich).
#     Step 39 (the owner's VE Analyze) cut 30/35 kPa x 900/1200 3-15 %, the same cells step 30 cut and step 33 put back. +3 %: the middle.
#     Step 45 correction: its needed-VE figures used 'Fuel: Total cor', which also holds the always-on air-density and fuel-pressure
#     corrections (0.87 at idle, about 0.95 at 50-80 kPa), so they read 3-5 % low there. Redone with only warm-up x EGO: 60/70/80 kPa x 1200
#     need 59.7/58.9/59.7 (table 60.4/64.9/66.1: fine or rich, kept); 50 kPa x 1200 needs 62.0 (table 58.4, 6 % lean) -> back to 62.1.
#     Revert: 30/900 44.5, 30/1200 45.0, 35/900 45.4, 35/1200 46.4, 50/1200 58.4.
_ve = get_array('veTable1')
_c47 = {(2, 1): (44.5, 45.8), (2, 2): (45.0, 46.4), (3, 1): (45.4, 46.8), (3, 2): (46.4, 47.8), (6, 2): (58.4, 62.1)}
for (_r, _c), (_old, _new) in _c47.items():
    assert abs(_ve[_r * 16 + _c] - _old) < 0.05, (_r, _c, _ve[_r * 16 + _c])
    _ve[_r * 16 + _c] = _new
set_array('veTable1', _ve)

# 48. B2, the misses that remain after step 46: hot cranking fuel a further 10 % (125-225 F bins; 100 F unchanged).
#     12-14 21:43 (15c, the owner: "still a stumble"): event 1 after the fire now fires (+10/+15 rpm), but start 2 still misses events 3-4
#     (-32, -31) and AFR 0.3-1.0 s after the fire is 10.1-11.3 on 15c, 10.6-11.3 on 15b, 10.2-10.3 on 15a, vs 9.3-10.4 before step 44
#     (target about 14; the clean 68 F start read 11.5-12). Step 44's 20 % cut is the only change that moved both the misses (4-6 -> 2-3)
#     and that AFR. Misses rotate across cylinders (not hardware) and come while the mixture is rich. ASE cannot give it: step 25 needs it
#     for the 4-7 s window, which still reads 1.055-1.089 lean on 15c. Cranking PW model (49 cranks, within 2 %; holds on the 15a-15c
#     logs too, see the test): at 150 F 9.7 -> 8.8 ms, at 175 F 8.6 -> 7.9 ms. 100 F kept: the one 106 F start on 15a was the cleanest
#     logged (700 rpm 0.20 s after the switch). The INI help says near 100 % hot at sea level; at baro 80 that is 80 %, so 90 % at 225 F
#     is still above it. Risk: slower hot fire (S1, fire within 1.0 s; now 0.47-0.73 s). Revert: 161/142/123/108/100 at 125-225 F.
_cp = get_array('crankPctTable')
assert _cp == [386.0, 361.0, 325.0, 280.0, 188.0, 161.0, 142.0, 123.0, 108.0, 100.0], _cp
set_array('crankPctTable', _cp[:5] + [145.0, 128.0, 111.0, 97.0, 90.0])

# 49. B1/B2 cold start: cold cranking fuel x 0.80 (crankPctTable 0-75 F), the same altitude correction step 44 made at 100-225 F.
#     The owner 12-15: "why not work on the cold start? It stumbles too". 0-75 F are still AMP's sea-level values (386/361/325/280);
#     the cranking pulse has no barometer term (step 44 model), so at baro 80 they are 25 % richer than AMP meant, as the hot bins were.
#     Cold starts on 12-14 (wideband valid): 37 F (10:45) and 55 F (20:57) read AFR 11.1-12.5, 0.76-0.83 of target, for 2 s after the
#     fire (hot starts read 0.66-0.79 before step 44); time from the first injection to the fire 0.67 / 0.60 s, vs 0.20-0.40 s on every
#     complete hot-start record on 12-14 and 0.27-0.33 s at 68-85 F. On the hot side the 20 % cut did not slow the fire (median 0.27 s
#     before step 44, 0.20 s after). Cranking PW model checked on 25 logged cold cranks (37-98 F, 11-22 to 12-14): median 1.014.
#     At cold the engine stays in cranking mode through the first fires (37 F: 319, 244, 342 rpm), so the cut also feeds those fires.
#     Also removes the kink step 44 left at 75 -> 100 F (280 -> 188, -33 %); now 224 -> 188 (-16 %), AMP's own shape.
#     Cranking PW model: 37 F 21.9 -> 17.5 ms, 55 F 20.2 -> 16.2 ms. Step 48's extra 10 % is NOT applied (no cold evidence for it).
#     Risk: slower cold fire (startcheck S1 now 1.47 s at 37 F, 1.13 s at 55 F: both already FAIL the 1.0 s gate). Revert: 386/361/325/280 at 0-75 F.
_cp = get_array('crankPctTable')
assert _cp == [386.0, 361.0, 325.0, 280.0, 188.0, 145.0, 128.0, 111.0, 97.0, 90.0], _cp
set_array('crankPctTable', [float(round(x * 0.80)) for x in _cp[:4]] + _cp[4:])

# 50. ON AGAIN 12-17 (the owner: "Also. Set launch control."; tune 17d). Parked 12-15 ("remove the launch control for now in a new tune" -> 15g..17c were
#     built without it, i.e. NB2_LAUNCH=0, launch_opt_on "Off"). Now the default: set NB2_LAUNCH=0 to build without it (that rebuilds 15g-17c).
#     Re-checked 12-17 on the 12-14, 12-16 and 12-17 drives (clutch polarity and "would it ever act": see the test): values unchanged from 15f.
#     Launch control (the owner 12-15: "implement into the current tune, launch control with valid values"). Owner request, P3 feature;
#     no start, idle or fuelling setting is touched, and it can only act with the clutch pressed, throttle above 20 % and VSS1 under 5 mph.
#     Input: `launch_opt_pins` stays "Digital Switched In 1": AMP's MM0105 install guide lists Digital In 1 = "Clutch Signal", OE clutch
#     switch connected internally (jumper J6). Logged proof the clutch reaches the ECU: in the 12-14 14:54 drive a port bit (porteh bit 2)
#     drops 176 times, for about 1 s at every gear change (rpm/VSS ratio 211 -> 124 -> 85 -> 64 -> 52 across it), low on 66 % of standstill
#     samples and 5 % of on-throttle driving; it never moves in the stationary logs. Polarity (low = pressed) still to confirm on the car:
#     key on, the "Launch in" indicator must light with the pedal down and go out with it up.
#     Values: "Launch" only (no flat shift: full-throttle clutchless-lift shifts load the stock gearbox and clutch).
#     Hard limit 4000 rpm, soft zone 200 rpm with spark retarded to 3 deg (AMP's values): a starting point for an NA 1.8 at baro 80
#     (about 80 % of sea-level torque); adjust in 250 rpm steps from launch logs (bog: up; wheelspin: down). At or below the CLT rev limit
#     from 32 F up (4000-7000 rpm), so it never raises a limit. Limiter method fuel cut, like the main limiter (step 4): spark cut would send
#     unburned fuel into the refitted catalyst. Launch fuel add (+1.5 ms on both banks, AMP default) off: extra fuel while held on the limiter
#     only washes bores and fouls plugs (#1/#4 sooted on 12-13). Timed retard after launch off: an NA car at altitude needs no traction
#     retard, and it would cut power and heat the exhaust. VSS1 lock-out 25 -> 5 mph (22 x 0.1 m/s = 4.92 mph): launch arms only at a
#     standstill, so clutch-in throttle blips while rolling (rev-matched downshifts under 25 mph) never meet the limiter.
#     Debounce 0.001 -> 0.010 s, the firmware default in the INI help, against switch bounce as the clutch is released.
#     Not changed: TPS arm 20 %, the rpm-arm rule, flat-shift values (feature off). Revert: launch_opt_on "Off" (the rest is inert then).
assert get_array('launch_hrd_lim') == [5000.0] and get_array('launch_maxvss') == [25.05328] and get_array('launch_debounce') == [0.001]
for _n, _old in (('launch_opt_on', '"Off"'), ('launchlimopt', '"Spark Cut"'), ('launch_opt_bank', '"Both"'), ('launch_opt_retard', '"On"'), ('launch_opt_pins', '"Digital Switched In 1"')):
    _m = re.search(r'<constant[^>]*\bname="%s"[^>]*>([^<]*)</constant>' % _n, t); assert _m and _m.group(1) == _old, (_n, _m and _m.group(1))
if os.environ.get('NB2_LAUNCH') != '0':
    set_scalar('launch_opt_on', '"Launch"')
    set_scalar('launchlimopt', '"Fuel Cut"')
    set_scalar('launch_opt_bank', '"Off"')
    set_scalar('launch_opt_retard', '"Off"')
    set_scalar('launch_hrd_lim', '4000.0')
    set_scalar('launch_maxvss', '4.92118')
    set_scalar('launch_debounce', '0.010')

# 51. B15 start stumble about 2 s after the fire (the owner 12-15 on the 42 F cold start, tune 15g: "Stumble about 2 s in").
#     Cam target 0 in the cells every start passes through: 1600 rpm column 90/100 % rows (11.5/13.0 -> 0) and 2000 rpm column
#     50/60/70 % rows (15.7/17.8/19.5 -> 0). The ECU does not drive the cam while cranking (duty 0); at the switch to run mode the
#     target starts at 12.4-13.0 (1600 rpm column, 100 % row: MAP still 75-81 kPa) and only slews down, so the controller winds up
#     (duty 36-94 %) while the cam cannot move yet (no oil pressure; cold oil slower). Cold starts then flare through 1800-2000 rpm
#     at 55-70 % baro and get 15-18 deg more from the 2000 rpm column. When the oil pressure arrives the cam swings past its target:
#     all 21 starts logged 12-14/12-15 with a target above 5 deg in the first 1 s swung 16-42 deg past it at +0.7-2.1 s; the 4 with the
#     target held 0 by `vvt_startdelay` did not, nor did 12-14 20:57 (delay ended at +2.1 s, oil pressure up: target 6, swing -2). 12-15 12:13 (42 F): target 15.4 at +1.0 s
#     (1966 rpm, 54 %), cam -3 deg at 73 % duty, then 21.8 deg at +1.66 s against a 6.1 target; rpm 1977 -> 1634 at +2.5 s, 110 below
#     the idle target, MAP 36 -> 41 kPa, recovered as the cam came back to 0: the felt stumble. Replay (bilinear model of the table,
#     median error 0.04 deg where the target is not slewing): max target in the first 2.5 s of the 26 logged starts 12.4-17.8 -> 0-3.1.
#     Driving cost (12-14 14:54, 39 min): 5.4 % of throttle-open moving samples (2.4 % of all moving) change, median -5.4 deg, ~2000 rpm, 71 %;
#     the 80-100 % rows from 2000 rpm up (full throttle) and everything from 2500 rpm up are unchanged. Engine view: the cam rests at 0
#     with no oil pressure, so 0 is its parked position; less overlap below 2000 rpm also lowers low-rpm knock tendency. The cam follows
#     its target within 1-3 deg while driving, so no OCV fault is hidden. Not changed: PID gains, `vvt_startdelay`, `vvt_slew`.
#     Risk: VE cells at 2000-2500 rpm, 40-57 kPa were fitted with the cam at 15-20 deg; EGO corrects at cruise, check veweighted on the
#     next drive. Revert: the five values above.
vt51 = get_array('vvt_timing1'); nv51 = len(get_array('vvt_timing_rpm')); vl51 = get_array('vvt_timing_load')
assert get_array('vvt_timing_rpm')[:2] == [1600.0, 2000.0] and vl51 == [20.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
STEP51 = {(6, 0): 11.5, (7, 0): 13.0, (2, 1): 15.7, (3, 1): 17.8, (4, 1): 19.5}   # (load row, rpm column): old value
for (r, cc), old in STEP51.items():
    assert vt51[r*nv51 + cc] == old, ((r, cc), vt51[r*nv51 + cc])
    vt51[r*nv51 + cc] = 0.0
set_array('vvt_timing1', vt51)

# 52. B16 brief rich blips at idle (the owner 12-15 on 15h: "There are periods of brief rich blips 'Accel Enr: increases past
#     100 percent'"). Accel enrichment fires with the throttle shut: 21 times in 144 s of closed-throttle running on 12-15 12:27
#     (8.7 per minute; 12:13 cold start 8.5/min), TPS 0.2 % flat, the TPS input flickering one count (ADC 102/103). Each blip
#     adds 1.2-1.6 ms (the taeColdA cold adder) to a ~4 ms pulse for 0.1-0.2 s: AFR 13.3 -> 11.6. Step 16 lowered tpsThresh
#     15 -> 3 %/s; its noise check used the logged TPSdot (14 Hz), but the ECU computes TPSdot faster than the log samples it.
#     Before step 16 (all logs to 12-01 16:18, thousands of seconds of closed throttle) there were 0 idle blips; since, 0.5-8.7
#     per minute. Logged |TPSdot| at steady closed throttle (TPS ADC within 1 count): 99.99 % of 203k samples under 4.1 %/s,
#     blips seen at logged 1-4 %/s. 10 %/s is 2.4x that. Cost: the lean roll-ons step 16 fixed are gone - on the 12-14 14:54
#     drive, moving at 3-10 %/s the mixture is 0.934 of target with AE and 0.942 without (rich either way), so nothing lost.
#     Not changed: taeBins, taeColdA, taeTime, tpsProportion (TPS only), mapThresh (MAP AE off).
assert float(re.search(r'<constant[^>]*\bname="tpsThresh"[^>]*>([^<]*)<', t).group(1)) == 3.0   # step 16's value
set_scalar('tpsThresh', '10.0')

# 53. B2, the last start imperfection (the owner 12-15 on 15i: "Starts were almost perfect ... dial that last imperfection out").
#     12-15 12:27 + 12:53 (15h/15i, 8 starts): at CLT 110-172 F rpm hangs or dips once at +0.15-0.25 s after the fire (172 F:
#     438 450 567 545 594 735; 141 F: 447 458 577 553 612) while the mixture is at its richest, min AFR 9.4-9.7 at 115-172 F (110 F:
#     10.4, no richer than 99 F - not explained by min AFR); at 70-100 F no hang (402 533 626 870 ...), min 10.4-10.8. rpm at +0.5 s falls with CLT: 1580-1640 (70-100 F), 1517 (110),
#     1410 (115), 1249 (141), 1067 (172). Step 48's 10 % hot cut moved it the right way: 141-178 F starts rpm +0.5 s ~800-1180
#     (median ~990, 15a-15c) -> 1067-1249, mean AFR 0.3-1 s 10.1-10.6 -> 10.5; fire 0.53-0.73 -> 0.67-0.80 s (S1 limit 1.0).
#     Ruled out: the cam kick (12-14 hot starts with the controller still off, duty 0, caught no better: rpm +0.5 s 533-961 vs
#     805-1038 with duty 94 %). Another x 0.90 at 125-225 F; 225 F becomes 81 % = the manual's "near 100 % when hot" x baro 0.80.
#     100 F kept (99-100 F starts clean). Risk: slower hot fire (S1). Revert: 145/128/111/97/90 at 125-225 F.
_cp = get_array('crankPctTable')
assert _cp == [309.0, 289.0, 260.0, 224.0, 188.0, 145.0, 128.0, 111.0, 97.0, 90.0], _cp
set_array('crankPctTable', _cp[:5] + [131.0, 115.0, 100.0, 87.0, 81.0])

# 54. B2/B13 hot starts, the 3-7 s lean hump (the owner 12-15 on 15j: "Done with hot start data ... make adjustments").
#     15j fixed the catch (150/172 F: engine catches 0.20 s after the first injection, 1.1-1.3 events; was 0.40-0.51 s on 15i), but
#     3-7 s after a hot start AFR runs 15.3-16.5 against 14.6 while afterstart enrichment fades, rpm sags, then bumps when it recovers.
#     4 hot starts (141-172 F, 15i/15j), median lambda by second: 2-3 s 1.014, 3-4 1.024, 4-5 1.051, 5-6 1.082, 6-7 1.055, 7-8 1.021,
#     then 0.99-1.03. Fuel needed for lambda 1 (logged warm-up cor x lambda) follows ASE's own straight-line fade, just longer.
#     Steps 9/25 fixed this same pattern; steps 44/48/53 then cut the cranking fuel whose puddle had been covering the rest.
#     ASE % unchanged (2-3 s is on target). Count x 1.25 at 150-225 F (best of x1.0-1.4 in the replay: worst error 2-12 s 8.2 % ->
#     3.6 %; 3-7 s worst 1.082 -> 1.036, 7-12 s worst 0.971). The replay model (linear fade in ignition events) ends ASE within
#     0.2-0.4 s of the logged end on all 6 starts at 110-172 F. 125 F and colder unchanged (110-115 F starts 0.95-0.99, fine).
#     200/225 F: no start logged that hot on 15h-15j; scaled with 175 F as step 9 set them together. Revert: 330/330/330/300.
_ac = get_array('aseCntTable')
assert _ac == [520.0, 520.0, 520.0, 500.0, 270.0, 330.0, 330.0, 330.0, 330.0, 300.0], _ac
set_array('aseCntTable', _ac[:6] + [412.0, 412.0, 412.0, 375.0])

# 55. crankingRPM 400 -> 490 (EXPERIMENT; the owner chose it 12-15 after "very slight hickup", "right at the catch").
#     Every tooth log since the coils were fixed (13 starts, 12-14 11:11 to 12-15 16:34): the first firing after the catch (event 1) gains
#     -27..+15 rpm while the catch gains +195..+220 and event 2 +101..+136; all 30+ tooth-logged starts since 12-01 show it, through every
#     fuel change (steps 44, 53; AFR 9.3-12 at the time), so it is not fuel. Event 1 is where the ECU leaves cranking (the catch reads 411-457
#     rpm, over 400): spark 10 -> 12 deg, dwell 9.1-9.6 -> 4.5-4.8 ms, and the logged Timing err is -19..-25 % on 5 of 6 15k starts
#     (2-7 % one sample earlier, 11 % or less after). With 490 the catch and event 1 stay on cranking spark and dwell: event 1 runs at
#     400-463 rpm in the tooth logs (ECU log 401-466), event 2 at 526-594 (ECU log 517-640), so the ECU leaves cranking one event later,
#     when the rpm rise per event is smaller. Cost: one more event on cranking fuel (batch, 2 pulses a cycle) - richer early mixture,
#     most on warm/cold starts. Mechanism not proven: the tooth log decides (event 1 should gain 50+ rpm). Revert: 400.
#     REVERTED (12-15 17:01 log on 15l, 5 hot starts 146-178 F, no tooth log): worse. rpm 0.5 s after the fire 748-999 (15k 1116-1160),
#     dips of 50-69 rpm at 0.15-0.5 s on 3 of 5 (none on 15k), richest AFR 9.2-9.8 (15k 9.4-9.9): the extra cranking fuel. And the sample
#     after the catch, still on cranking spark and dwell on 4 of 5, gained only +7..+16 rpm (15k 0..+13): leaving cranking is not the cause.
#     The tune stays at 400 (= tune 15k); nothing is set here.
assert float(re.search(r'<constant[^>]*\bname="crankingRPM"[^>]*>([^<]*)<', t).group(1)) == 400.0   # step 36's value, kept

# 56. AFR safety (lean protection) on for loaded running at this altitude. The owner 12-16: "I want this car 100% drivable after one
#     drive tomorrow. redline pulls and everything". Knock is not monitored (B4), so a lean failure at full throttle (pump, filter,
#     wiring) would go unseen. MS3 Setting Up 1.5, 4.9: compares the wideband with the AFR target table plus the difference table; after
#     the wait time it cuts spark for "Kill spark for", then fuel too; "Normal engine operation will resume only when your Throttle, MAP
#     and RPM are less than the limits you set"; "On vehicles fitted with a catalyst, 0.0 should normally be specified" (the car has its cat).
#     Values: On; enable above 70 kPa (was 100: never reached here, full throttle is 79-81 kPa at baro 80-82) and 2500 rpm (kept); wait 0.5 s
#     (kept); kill spark 0.5 -> 0.0 s (cat); resume below TPS 20 % (kept), MAP 95 kPa (kept, always true unboosted) and rpm 2000 -> 7500
#     (above the 7000 limiter), so the engine comes back as soon as the throttle is lifted instead of coasting with no fuel down to 2000 rpm
#     in traffic. Difference table unchanged: its lowest load row (85 kPa) applies to every unboosted MAP and holds 1.0 AFR at every rpm,
#     so it trips at target + 1.0 (12.8 -> 13.8 at full throttle) held 0.5 s. Replay (logs 12-14 on, 380 s above 70 kPa and 2500 rpm,
#     incl. the 12-14 14:54 pulls to 7035 rpm): longest run past target + 1.0 is 0.07 s (a neutral free-rev snap on 12-15 16:34), so no false
#     trip; the 11-29 12:11 log (lean tune, 15.8 vs 13.1 at 75 kPa) would have tripped. Does not touch starting, idle or cruise below
#     70 kPa. It does not protect against knock. Revert: Off and the old values.
assert re.search(r'name="maxafr_opt1_on">"Off"<', t)
for _n, _old, _new in (('maxafr_en_load', '100.0', '70.0'), ('maxafr_spkcut_time', '0.5', '0.00'), ('maxafr_ret_rpm', '2000.0', '7500.0')):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>([^<]*)<' % _n, t).group(1) == _old, _n
    set_scalar(_n, _new)
set_scalar('maxafr_opt1_on', '"On"')

# 57. Knock input LISTEN-ONLY (B4). The owner 12-16: "Build 16b" after the knock research. Whether the MM0105 reads the factory knock
#     sensor is not documented (AMP/DIYAutoTune MM0105 pages show only the rear connector: pin B Knock Sensor 2; the sister MM9900 page
#     lists the factory knock sensor at 3F) and the logs cannot show it: 'Knock in' reads 0 on every log while knk_option is Disabled.
#     So: knock control "Safe Mode" with maximum retard 0.0 deg (INI minimum 0.0): the ECU measures and logs the knock level but can never
#     take timing out. Input stays "Internal" (Knock In 1, one sensor, AMP's bandpass 7.27 kHz, integrator 150 us, per-cylinder
#     monitoring, DEBUG off). Detection window widened for the baseline only: 1500-6000 -> 700-7000 rpm (idle to the limiter; with 0
#     retard a false reading costs nothing). Window output pin "Tach Out" -> "Off": AMP left it on the pin the tachometer uses
#     (tacho_opt3f "Tach Out"); the manual says the window output is only for analogue mode, but Off removes any chance of it driving
#     the tach (needs a power cycle). Read on the next drive: a noise floor in 'Knock in' that rises with rpm = sensor wired; flat 0 =
#     not wired (or the level does not log with 0 retard, unverified). The same log gives the knock-free baseline for knock_thresholds.
#     Not protection: the ear stays the only knock check until thresholds are set and max retard is raised. Revert: Disabled, 10.0,
#     "Tach Out", 1500, 6000.
for _n, _old, _new in (('knk_option', '"Disabled"', '"Safe Mode"'), ('knk_maxrtd', '10.0', '0.0'), ('knk_pin_out', '"Tach Out"', '"Off"'),
                       ('knk_lorpm', '1500.0', '700.0'), ('knk_hirpm', '6000.0', '7000.0')):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>([^<]*)<' % _n, t).group(1) == _old, _n
    set_scalar(_n, _new)

# 58. B11 cruise fuel, first pass. The owner 12-16: "Build 16c" after the 12-16 15:26 drive on 16b (44 min, CLT 182-199 F, MAT 38-65 F).
#     Cruise (moving > 20 mph, TPS 2-40 %, MAP < 75 kPa, steady throttle, n=7686): AFR 13.4 against a 14.6 target with EGO median 93.9
#     and EGO at its 92.5 limit for 334 s, mostly 40-60 kPa x 2000-3000 rpm, so the closed loop could not remove it. tools/veweighted.py
#     (warm, steady, wideband shifted 3 samples, EGO divided out) on that log: 35-70 kPa x 2000-3700 rpm need 0.84-0.96 of the table
#     (weights 61-494, IQR 0.013-0.066). Same cells read 0.76-0.87 on the 12-13 drives (B11: steps 27-28 raised them on bad-coil logs).
#     Each cell takes veweighted's proposal: the 8 % cap, so most stay 5-8 % rich until a second pass. 30/35 kPa x 1200 rpm read 1.027
#     lean (weights 1082/858; the warm-up idle and post-start cells), +2.6 %. Left out: 15/25 kPa (closed-throttle coast), 30 kPa x 2600
#     (IQR 0.074), the 80 kPa row (full throttle: pullcheck 0.978-1.014 at 3700-6500 rpm on the same drive) and cells without data.
#     Roll-ons at 1200-2600 rpm ran 0.92 of target through these cells, so they get less rich too. Revert: the old values below.
_ve = get_array('veTable1')
_c58 = {(2, 2): (46.4, 47.6), (3, 2): (47.8, 49.1), (3, 4): (58.0, 55.4), (3, 5): (59.9, 57.5),
        (4, 4): (68.8, 63.3), (4, 5): (72.9, 67.1), (5, 4): (75.2, 69.2), (5, 5): (77.0, 70.8),
        (6, 4): (72.0, 66.2), (6, 5): (75.4, 69.4), (6, 6): (71.8, 66.1),
        (7, 4): (79.7, 73.3), (7, 5): (77.9, 71.7), (7, 6): (77.8, 71.6),
        (8, 5): (87.4, 80.4), (8, 6): (83.4, 76.7), (8, 7): (91.3, 84.0)}
for (_r, _c), (_old, _new) in _c58.items():
    assert abs(_ve[_r * 16 + _c] - _old) < 0.05, (_r, _c, _ve[_r * 16 + _c])
    _ve[_r * 16 + _c] = _new
set_array('veTable1', _ve)

# 59. B4 knock retard ON with thresholds measured on this engine. The owner 12-16: "Build 16c". The 12-16 15:26 drive on 16b (step 57,
#     listen-only) shows the sensor is wired: 'Knock in' rises with rpm (idle 10, 2000 rpm 15, 3000 22, 4000 30-33, 5000 36-39, 6000-6600
#     46-53 median), and at full throttle it matches closed-throttle fuel-cut coasting (no combustion) at the same rpm within 0-5 up to
#     5500 rpm, so the 10 pulls to 6631 rpm (spark 29-33 deg, 91 octane) show no knock. Per-cylinder channels: cyl 2/3 louder than 1/4 in
#     every condition, coasting included (sensor position). AMP's flat 50 % threshold would have been crossed by noise alone at 5200-6600.
#     MS3Pro EVO 1.6.1 manual 7.3.7.5: thresholds are set empirically from knock % logged in safe running; FOME's method: the curve just
#     over the top of the knock-free noise. knock_thresholds = ceil(1.15 x the highest of 'Knock in' and the four cylinder channels) within
#     +-250 rpm of each point, CLT >= 160 F (CLT scaling 100 %), the 3 s after each start left out: 1000 20.7, 1500 17.6, 2000 22.4,
#     2500 31.2, 3000 35.2, 4000 52.8, 5000 55.7, 6000 63.2 -> 26 up to 2000 rpm, then 36/41/61/65/73; 7000 = 100 (outside the window).
#     The 1500 point is 26, not 24: the 190 F hot restart's flare crossed 1500 rpm 1.0 s after the fire with cylinder 1 at 23.2
#     (97 % of 24, still decaying from the fire); 26 leaves 11 %. Worst ratio on the whole drive with this curve: 0.92 (5686 rpm pull).
#     The 1.15 margin is my choice, not a sourced number. Which value the ECU compares (overall or per cylinder) is not documented; the curve is
#     above both. Window back to AMP's 1500-6000 rpm: the only readings above the curve were the first 0.6 s after the two hot restarts
#     (700-1480 rpm, 26-51), and the manual warns valve-train noise masks knock at high rpm. Max retard back to AMP's 10.0 deg (Safe Mode,
#     coarse 3 deg, fine 1 deg, 2 knocks before control, MAP limit 105: all AMP's). Not proven: that the system catches a real knock (no
#     tap test). Check on the next drive: 'SPK: Knock retard' stays 0 in normal driving; any retard -> look at rpm, load and the per-cylinder
#     levels. Revert: knk_maxrtd 0.0 (listen only), 700, 7000, thresholds 50.
for _n, _old, _new in (('knk_maxrtd', '0.0', '10.0'), ('knk_lorpm', '700.0', '1500.0'), ('knk_hirpm', '7000.0', '6000.0')):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>([^<]*)<' % _n, t).group(1) == _old, _n
    set_scalar(_n, _new)
assert get_array('knock_rpms') == [500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 4000.0, 5000.0, 6000.0, 7000.0]
assert get_array('knock_thresholds') == [50.0] * 10
set_array('knock_thresholds', [26.0, 26.0, 26.0, 26.0, 36.0, 41.0, 61.0, 65.0, 73.0, 100.0])

# 60. B15 (P1) cam swing after the start: `vvt_startdelay` 10.0 -> 25.5 s (the INI maximum). The owner 12-17: "Fix cam swing", and no more
#     test runs, so this step rests on the logs already taken. The delay counts from ECU power-up (SecL), not from the start: on every
#     logged start cranked less than 10 s after key-on the controller switched on at SecL 9-10 (12-14 11:25 x2, 20:57, 21:43 262 s;
#     12-15 16:34 56 s). Those 5 starts had no swing (the cam reading only decays to -3 deg and never rises again), and when the
#     controller came on 2-7 s after the fire it held the cam at -2.7..+0.6 deg with duty 33-44 %. All 13 starts in the same 5 logs
#     cranked after the delay had run out (SecL 18-32) had the controller on at the fire and swung to 30.6-42.5 deg (12-17 47 F: 37 deg
#     at +3.0 s, rpm 1906 -> 1657), whatever the target (step 51 holds it at 0 and the swing stayed). 9 of those 13 were cranked
#     within 25.5 s of key-on. Mechanism in the logs: the cam reading starts
#     at its 264.6 rest register and halves each cam event (131 -> 64 -> 31 -> 5) before it is real; the controller reads that as the cam
#     racing toward its target and drives 70-94 % duty (cold: -3.3 deg below the 0 target winds it to 80-83 %), then the cam overshoots
#     when oil pressure arrives. 25.5 s means any start cranked within about 24 s of key-on runs its first 20+ s with the cam parked, as
#     those 5 clean starts did. Cost: until 25.5 s after key-on the cam stays at 0, so driving off inside that time gives up some
#     part-throttle cam (target 15-27 deg above 2000 rpm) for those seconds; the engine is in warm-up then anyway. Starts cranked more
#     than 25.5 s after key-on (the old 30 s wideband wait) still swing; firmware 1.6.1 has no other start hold for the cam (INI: only
#     vvt_startdelay, vvt_minclt, vvt_slew, PID). Not changed: PID gains (they track within 1 deg while driving), vvt_minclt (would not
#     cover hot restarts), error checking (vvt_opt5_err, undocumented here; the msextra manual was not reachable). Revert: 10.0.
assert re.search(r'<constant[^>]*\bname="vvt_startdelay"[^>]*>([^<]*)<', t).group(1) == '10.0'
set_scalar('vvt_startdelay', '25.5')

# 61. SD card log fields (logging only: no fuel, spark, idle or cam setting changes). The owner 12-17: "I have an android phone and I need an
#     adapter and every drive will have logs" -> "Yes" to adding channels to the ECU's own SD log. The card already logs every key-on: in every
#     laptop log 12-14..12-17 'SDcard status' has the "SD Log" bit (8) set 92-100 % of the time, 'SDcard error' 0, file numbers 286 -> 365
#     (tune: `log_style_on2` "Always", 64-byte blocks, 50 Hz, 10-min files; AMP MS3Pro 1.6.1 manual 8.2.2-8.2.3). Its field list
#     (`logFieldOffset` / `logFieldLength`, outpc byte offset and size per field) is AMP's: 21 fields, 39 of the 55 bytes a 64-byte block allows
#     (INI `sdlog_maxnumbytes`). It lacks what the analysis tools need: AFR target, EGO correction, VSS1 (driving vs parked), knock level and
#     retard, accel enrichment, lost-sync reason, the engine status bits (cranking, ASE, warm-up, AE) and the closed-loop idle target.
#     Added 9 fields, 14 bytes (53 of 55), kept in outpc offset order like the existing list. INI [OutputChannels]: engine 11 U08,
#     afrtgt1 12 U08, knock 32 S16, accelEnrich 42 S16, knockRetard 71 U08, syncreason 95 U08, egocor1 300 S16, vss1 336 U16,
#     cl_idle_targ_rpm 434 U16. Revert: the old 21-entry lists asserted below.
_old_off = [0, 2, 6, 8, 16, 18, 20, 22, 24, 26, 38, 40, 48, 50, 54, 58, 94, 252, 352, 364, 372]
_old_len = [2] * 16 + [1, 1, 2, 2, 1]
assert get_array('logFieldOffset') == _old_off + [0] * 79 and get_array('logFieldLength') == _old_len + [0] * 79
_fields = sorted(list(zip(_old_off, _old_len)) + [(11, 1), (12, 1), (32, 2), (42, 2), (71, 1), (95, 1), (300, 2), (336, 2), (434, 2)])
assert sum(n for _, n in _fields) == 53 and all(a[0] + a[1] <= b[0] for a, b in zip(_fields, _fields[1:]))
set_array('logFieldOffset', [o for o, _ in _fields] + [0] * (100 - len(_fields)))
set_array('logFieldLength', [n for _, n in _fields] + [0] * (100 - len(_fields)))

# 62. B5 (P2) revs stay high while rolling to a stop during warm-up. The owner 12-17, on 17a: "when the car was still warming up. At stop the
#     revs were still higher than normal" ... "until it gets to 0 mph". AMP 1.6.1 manual 7.4: on throttle lift the valve opens to the initial-value
#     table (X = target rpm, Y = CLT with step 41) + the dashpot adder, and idle control (PID) only starts below 4.9 mph (step 13). Steady idle
#     valve need vs the table at the target rpm, from the 12-16 and 12-17 logs (stationary, throttle shut, rpm within 30 of the target; valve %):
#       CLT band    n     need   table(target,CLT)   table - need
#       40-60 F    519    33.7        47.0              +13.2
#       60-80 F    732    32.5        42.6              +10.1
#       80-100 F   719    30.2        37.4               +7.3
#       100-120 F  940    29.0        35.9               +6.9
#       180-200 F 2258    23.1        26.1               +2.9   <- hot: the roll-to-stop the owner is happy with (B5 improved, min 955-982 rpm)
#     The valve held while coasting (TPS 0, over 6 mph) is 50.6 / 47.4 / 43.5 / 38.8 / 33.3 / 32.1 % at 40-70 / 70-90 / 90-110 / 110-130 / 130-150 /
#     170+ F, i.e. 17 / 15 / 13 / 10 / 5 / 9 % above the steady need (about 55 rpm per %, so up to +800 rpm: 12-17 at 97 F rolled in clutch-in at
#     1,900 rpm, 1,574 at the stop, on target only 6 s later; the same move hot is +200-300). The AMP rows are 6-10 % too high for this engine
#     with the new idle valve. Fix: lower the 20 and 50 F rows by 26 steps (10.2 %), the 80 and 110 F rows by 11 steps (4.3 %), 140 F row
#     untouched, every rpm column alike (shape kept). Table minus need then reads +3.0 / +3.9 / +3.0 / +2.6 / +2.9 % across the bands, the hot
#     relation, never below the need (no undershoot at idle entry). The 20 F row has no idle data (coldest 47 F): lowered like 50 F, still above
#     the need there. Duty and steps twins are the same byte (step 24), changed together. Not seen on the car. Revert: the old 25 values asserted below.
_iv_old_s = [97.0, 110.0, 125.0, 138.0, 148.0, 82.0, 94.0, 110.0, 122.0, 133.0, 61.0, 74.0, 89.0, 102.0, 112.0, 61.0, 74.0, 89.0, 102.0, 112.0, 47.0, 59.0, 74.0, 86.0, 97.0]
assert get_array('pwmidle_cl_initialvalues_steps') == _iv_old_s
assert all(abs(d - s * 0.392) < 0.0005 for d, s in zip(get_array('pwmidle_cl_initialvalues_duties'), _iv_old_s))
_iv_shift = [26, 26, 11, 11, 0]                       # rows 20 / 50 / 80 / 110 / 140 F
_iv_new_s = [s - _iv_shift[i // 5] for i, s in enumerate(_iv_old_s)]
def _set_exact(name, values, nd):                     # TunerStudio style: shortest text that keeps the value ("49.0", "43.12", "38.024")
    global t
    rx = re.compile(r'(<constant[^>]*\bname="%s"[^>]*>)(.*?)(</constant>)' % re.escape(name), re.S)
    m = rx.search(t); assert m, name
    toks = list(re.finditer(r'-?\d+(?:\.\d+)?', m.group(2))); assert len(toks) == len(values)
    out, pos = [], 0
    for tok, v in zip(toks, values):
        s = ('%.' + str(nd) + 'f') % v
        s = s.rstrip('0'); s = s + '0' if s.endswith('.') else s
        out.append(m.group(2)[pos:tok.start()]); out.append(s); pos = tok.end()
    out.append(m.group(2)[pos:])
    t = t[:m.start(2)] + ''.join(out) + t[m.end(2):]
_set_exact('pwmidle_cl_initialvalues_steps', _iv_new_s, 1)
_set_exact('pwmidle_cl_initialvalues_duties', [round(s * 0.392, 3) for s in _iv_new_s], 3)

# 63. FLYIN' MIATA 36-2 CRANK WHEEL, commissioning file (only with env NB2_WHEEL36=1; tune 18a). The owner 12-18: "I get the 32 teeth wheel today"
#     -> "36 teeth" -> "it's the fm one for the 02 miata". AMP MS3Pro 1.6.1 manual 5.3: decoder "Miata 36-2" "is specifically written for
#     '99-'05 Mazda Miatas running the Flyin' Miata crank trigger and the stock '99-'05 cam sensor. Supports full sequential ignition and VVT.
#     Ignition input capture needs to be set to Rising Edge ... uses Hall effect sensors" (the generic "Toothed wheel" mode has no Miata cam/VVT
#     support noted; "HD32-2" is a Harley decoder with no cam sensor). Flyin' Miata's page: "Designed to use factory sensors, this bolts in place
#     of the OE four tooth wheel ... you need to use a 99-05 crankshaft sensor" (this car has one). The wheel changes what the ECU reads, so
#     NOTHING from the 4-tooth wheel carries over except the settings below, and no log exists for it:
#       - `spk_mode0` "Miata 99-05" -> "Miata 36-2". The INI shows no other field for this mode (the tooth fields belong to "Toothed wheel").
#       - `timing_flags` "Use Table" -> "Fixed timing" (`fixed_timing` is already 10.0): until the trigger offset is checked with a timing light
#         the real spark angle is unknown, and the table's 30-33 deg at load could land far more advanced. The owner sets "Use Table" back after
#         the check (or gets tune 18b from me with the measured offset). `crank_timing` 10 stays (cranking uses it in either mode).
#       - NOT changed because no source gives a value: `triggerOffset` stays 10.0 (the 4-tooth wheel's number, a PLACEHOLDER; forum posts for
#         other 36-2 wheels report -24, -9 and "close to 0", so it must be found with the light) and `ICIgnCapture` stays "Falling Edge"
#         (AMP's base tune for the 99-05 mode on this ECU; the manual says Rising Edge for both modes, which AMP's own base tune does not
#         follow, so the right edge on the MM0105 is UNVERIFIED: INI help says a wrong edge drifts the timing with rpm and the tooth logger
#         shows it). `vvt_min_ang1` 264.6 was measured with the old decoder: re-read the cam angle at rest after the swap.
#     Reproducibility: default builds (17a-17d) are unchanged; this step runs only with NB2_WHEEL36=1. Revert: "Miata 99-05" and "Use Table".
if os.environ.get('NB2_WHEEL36') == '1':
    assert re.search(r'<constant[^>]*\bname="spk_mode0"[^>]*>([^<]*)<', t).group(1) == '"Miata 99-05"'
    assert re.search(r'<constant[^>]*\bname="timing_flags"[^>]*>([^<]*)<', t).group(1) == '"Use Table"'
    assert re.search(r'<constant[^>]*\bname="fixed_timing"[^>]*>([^<]*)<', t).group(1) == '10.0'
    assert re.search(r'<constant[^>]*\bname="triggerOffset"[^>]*>([^<]*)<', t).group(1) == '10.0'
    assert re.search(r'<constant[^>]*\bname="ICIgnCapture"[^>]*>([^<]*)<', t).group(1) == '"Falling Edge"'
    set_scalar('spk_mode0', '"Miata 36-2"')
    set_scalar('timing_flags', '"Fixed timing"')

# 64. B11 cruise fuel, second pass. The owner 12-18: "Build cruise trim" after the 12-18 16:04 drive (23.5 min, CLT 48-196 F, MAT 46-57 F; the car
#     ran 17d plus a 6500 rpm limit and 1-2 deg less high-load spark, none of which touch fuel, so the VE table was 17d's). Step 58 was predicted to
#     leave cruise at 0.943 of target (12-16 replay); this drive measures 0.934-0.949 at the same cells, the prediction held. tools/veweighted.py
#     (warm, steady, wideband shifted 3 samples, EGO divided out): 50 kPa x 2600/3100 rpm 0.944/0.937 (weights 95/83, IQR 0.013/0.009), 60 kPa
#     0.949/0.939 (229/182, IQR 0.021/0.020), 70 kPa x 3100 0.934 (127, IQR 0.030); 70 kPa x 2600/3700 0.943/0.934 (weights 51/38, IQR 0.013/0.008,
#     under the weight-60 bar, taken so the 70 kPa row does not get a dip at 3100 between two uncut neighbours). Each cell takes its mean factor
#     (-5.2 to -6.6 %, inside the 8 % cap). 45 kPa x 3100 (weight 39, factor 0.882, IQR 0.019) takes -7.9 % (inside the 8 % cap) because 50 kPa x 3100 now
#     sits below it in fuel (VE x MAP 3095 against 3146) and fuel must rise with load. Left out: the other 40/45 kPa cells (weights 13-29, IQR up to
#     0.065), 15/25 kPa (closed-throttle coast), idle
#     cells (0.98-0.99, fine) and the 80 kPa row: pullcheck 0.975-1.005 at 3100-6000 rpm on this drive (1.032 at 6500, weight 33), the same band
#     step 58 accepted. Revert: the old values below.
_ve = get_array('veTable1')
_c64 = {(5, 6): (69.9, 64.4), (6, 5): (69.4, 65.5), (6, 6): (66.1, 61.9), (7, 5): (71.7, 68.0), (7, 6): (71.6, 67.2), (8, 5): (80.4, 75.8), (8, 6): (76.7, 71.6), (8, 7): (84.0, 78.5)}
for (_r, _c), (_old, _new) in _c64.items():
    assert abs(_ve[_r * 16 + _c] - _old) < 0.05, (_r, _c, _ve[_r * 16 + _c])
    _ve[_r * 16 + _c] = _new
set_array('veTable1', _ve)

# 65. REV LIMIT 6500 rpm, kept from the owner's own tune (12-18 16:05, saved as tunes/car_CurrentTune_2026-12-18_1605_best-attempt.msq). The owner
#     12-18: "prevent ping, keep limit and launch control". The car runs 17d plus three changes made outside this repo; this is the first:
#     `RevLimNormal2` 7000 -> 6500 and the last two cells of the CLT curve `RevLimRpm1` (7000, 7000 at the two hottest coolant points) -> 6500, so
#     the curve now rises 4000/4500/5000/5500/6000/6500/6500/6500 and ends at the hard limit. Everything else about the limiter stays: fuel cut,
#     progressive retard, hysteresis 100, `RevLimMaxRtd` 12. 12-18 16:04 log with this limit: rpm peaked at 6495, the retard ramp starts about
#     6400 rpm (2-11 deg) and the fuel cut acted once (900 s). Launch control (4000 rpm hard limit) sits well under the curve, so it is untouched.
#     Revert: 7000 and 7000/7000.
assert re.search(r'<constant[^>]*\bname="RevLimNormal2"[^>]*>([^<]*)<', t).group(1) == '7000.0'
set_scalar('RevLimNormal2', '6500.0')
_rl = get_array('RevLimRpm1')
assert _rl == [4000.0, 4500.0, 5000.0, 5500.0, 6000.0, 6500.0, 7000.0, 7000.0], _rl
_rl[6] = _rl[7] = 6500.0
set_array('RevLimRpm1', _rl)

# 66. SPARK 1-2 deg LOWER AT LOAD, kept from the owner's own tune (the second of the three outside changes; same request as step 65). `advanceTable1`
#     is read on its own axes (`smap_table1` 30/40/45/50/55/60/65/70/75/80/90/95/100/150/200/250 kPa, `srpm_table1` 700/950/1200/1500/2000/2600/.../7500
#     rpm; NOT the fuel table's axes). Rows 65 kPa and up (10 rows), columns 2000-7500 rpm (12 columns, 120 cells): -1.0 deg at 2000 rpm, -2.0 deg from
#     2600 rpm up. Rows below 65 kPa (light load, cruise advance), the 700-1500 rpm columns and the idle advance are untouched. Full throttle at this
#     altitude (80 kPa row): 26.8 deg at 2600 rpm rising to 30.6 at 6000 and above, was 28.8 to 32.6. Replayed against the 12-18 16:04 drive (91 octane,
#     MAT 46-57 F, winter): pulls at 3500-6000 rpm (470 samples) read a median 0.65 of the knock threshold and never above 0.89 inside the
#     1500-6000 rpm window, so the table was not knocking before the change and the cut only adds margin. Cost: not measured (no pull with both
#     tables); the loss is likely small but I have not tested it. Revert: add 1.0 at 2000 rpm and 2.0 from 2600 rpm up to those 120 cells.
_sm = get_array('smap_table1'); _sr = get_array('srpm_table1')
assert _sm == [30.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0, 150.0, 200.0, 250.0], _sm
assert _sr == [700.0, 950.0, 1200.0, 1500.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0, 4900.0, 5400.0, 6000.0, 6500.0, 7000.0, 7200.0, 7500.0], _sr
_adv = get_array('advanceTable1')
assert abs(_adv[_sm.index(80.0) * 16 + 5] - 28.8) < 0.05 and abs(_adv[_sm.index(65.0) * 16 + 4] - 26.8) < 0.05
for _k in (65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0, 150.0, 200.0, 250.0):
    for _c in range(_sr.index(2000.0), 16):
        _adv[_sm.index(_k) * 16 + _c] = round(_adv[_sm.index(_k) * 16 + _c] - (1.0 if _sr[_c] == 2000.0 else 2.0), 1)
set_array('advanceTable1', _adv)

# 67. KNOCK PREVENTION AT LOW RPM AND HIGH LOAD (new, mine): `advanceTable1` rows 75, 80, 90 and 95 kPa, columns 1500 and 2000 rpm (8 cells), each -2.0 deg.
#     The owner 12-18: "prevent ping ... adjust what needs to be adjusted otherwise". Evidence: the 12-18 16:04 drive (23.5 min, 91 octane, CLT 172 F,
#     MAT 51 F) has one knock retard event (400.06-400.26 s): rpm 1613-1908, MAP 77-78 kPa, TPS 21-25 %, table spark 18.5-21.1 deg, VSS 0 (a stationary
#     rev, then the car moved at 400.9 s), only cylinder 2 over the 26 threshold (25.2, 30.0, 29.2, 28.8, 27.6, 26.0 against 26, i.e. up to 1.15x;
#     the other cylinders 11-12). The ECU answered within 0.13 s with 3 deg, then 1, then 0 (the system works). The pull-away continued at 80.9 kPa,
#     1635 rpm, spark 16.7 at 0.95 of the threshold, and 2672 rpm / 78 kPa / spark 27.4 read 1.01 once (no retard). Per cell, samples with TPS >= 15 %
#     and CLT >= 160 F, cylinder level / threshold: 1500-2000 rpm at 75+ kPa p95 1.00 max 1.15 (n=89), 2000-2500 rpm 0.81 / 0.92 (n=53), everywhere
#     else a median of 0.5-0.7 and a max under 0.95 (3000-6500 rpm). So the margin is thin in exactly the 1500-2500 rpm, 75+ kPa cells, and thick
#     elsewhere. It is NOT proven to be real knock: it was a stationary rev (VSS 0) on one cylinder, and the 12-16 data showed cylinders 2 and 3 louder
#     than 1 and 4 in every condition. Cutting 2 deg there costs some torque when the throttle opens to full load at 1500-2000 rpm (the car's lug
#     zone, where the owner raised timing in steps 18-26 for pull-away); not measured. Rows 75-95 so the table keeps falling with load: at 1500 rpm
#     the 70/75/80/90/95/100 kPa rows read 20.0/17.3/14.5/14.5/12.7/12.7 (were 20.0/19.3/16.5/16.5/14.7/12.7), at 2000 rpm 25.1/22.4/19.1/17.4/15.6/15.6
#     (were 25.1/24.4/21.1/19.4/17.6/15.7). The 100 kPa row at 2000 rpm (15.7) would then sit above the 95 kPa row, so rows 100-250 kPa in those two
#     columns are capped to the row below (one cell changes, 15.7 -> 15.6; nothing above 90 kPa is reachable naturally aspirated at this altitude).
#     The 70 kPa row and everything below, columns 1200 and lower and 2600 and up are untouched. Revert: add 2.0 deg back to the 8 cells and 0.1 to
#     100 kPa x 2000 rpm.
_adv = get_array('advanceTable1')
for _k in (75.0, 80.0, 90.0, 95.0):
    for _c in (_sr.index(1500.0), _sr.index(2000.0)):
        _adv[_sm.index(_k) * 16 + _c] = round(_adv[_sm.index(_k) * 16 + _c] - 2.0, 1)
for _c in (_sr.index(1500.0), _sr.index(2000.0)):
    for _k in (100.0, 150.0, 200.0, 250.0):
        _i = _sm.index(_k) * 16 + _c
        _adv[_i] = min(_adv[_i], _adv[_i - 16])
set_array('advanceTable1', _adv)

# 68. Tune comment (documentation only; the ECU never reads it). The tune in the car says "launch off", but launch control is ON (step 50).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="18c: 6500 rpm limit, launch control ON (clutch, 4000 rpm), knock retard ON (Safe Mode, max 10 deg), spark 1-2 deg lower at 65 kPa and up from 2000 rpm, 2 deg more at 1500-2000 rpm and 75-95 kPa, cruise fuel trim"', t, count=1)
assert _kc == 1

# 69. WARM-UP FUEL TRIM (tune 19a): `wueBins` at 60, 100.5 and 136 F, 130/109/105 -> 118/105/104 % (the other seven points unchanged).
#     The owner 12-19: "new warmup idle logs avail", then "Build trim" after the review (BUGS.md 12-19 review). Evidence: steady closed-throttle idle after
#     ASE, EGO divided out (`coldstart.py` method: measured AFR / target x EGO / 100, below 1 = rich), pooled by 10 F of CLT over the five cold-soaked starts
#     (start CLT 37-52 F: 12-14 10:45, 12-15 12:13, 12-16 15:26, 12-18 16:04, 12-19 09:01). EGO sits at 100 until the coolant passes about 100 F, so 50-99 F is open
#     loop. The curve in the tune (step 8) then gives: 50-59 F 0.814 (n=1659), 60-69 0.821 (1549), 70-79 0.828 (1416), 80-89 0.869 (1529), 90-99 0.897 (1817),
#     100-109 0.903 (1588), 110-119 0.921 (1751), 120-129 0.925 (1430), 130-139 0.893 (2004), i.e. AFR 11.6-12.9 against 14.5 at 50-99 F. Each of the five logs
#     shows the same (50-79 F: 0.77-0.86). The warm-up curve is 130 % at 60 F, so the mixture needed only about 104 %: either the curve is too rich for this engine
#     and the idle cells, or the wideband reads rich in a cold exhaust (not ruled out, unverified). Counter-evidence for cutting all of it: five starts of an engine
#     that was already warm or at least 55 F at the crank (12-14 20:57 and 21:00, 12-15 12:27, 12:53 and 16:34) read 0.90-0.99 at the same coolant temperatures
#     (70-79 F 0.903, 90-99 F 0.959, 100-139 F 0.99), and the curve has no input for how cold-soaked the engine is. So this takes about half of the cold excess out:
#     60 F 130 -> 118 (-9.2 %; half the 0.82 cold factor is 9 %), 100.5 F 109 -> 105 (-3.7 %; half of 0.90 is 5 %, held back because warm restarts at 99-106 F read
#     0.99), 136 F 105 -> 104 (-1.0 %: cold 0.89 but warm engines 0.99, so almost nothing). The 35.2 F point (148 %) and everything below it stay (no idle data
#     under 37 F), as do 158 and 171.6 F. Replay (same samples, each factor divided by its own WUE ratio): cold starts 0.814-0.897 -> 0.883-0.941 at 50-99 F
#     (still rich on the safe side), 0.903-0.925 -> 0.936-0.945 at 100-129 F; warm-engine starts 0.897-0.993 -> 0.974-1.023 (worst 1.023 lean at 100-109 F, where EGO
#     is active and has 7.5 % of authority). First 2 s after a 52 F fire: the total warm-up factor at the fire (logged 174 % = WUE 136 + ASE 38) drops by 8 points,
#     AFR/target 0.79-0.89 -> about 0.84-0.95 (the cranking pulse and the ASE amounts are untouched). The curve stays falling and ends at 100 %. Not seen on the car.
#     Revert: 130 / 109 / 105 at 60 / 100.5 / 136 F.
wue = get_array('wueBins'); tt = get_array('tempTable')
assert tt == [-40.0, -20.0, 0.0, 18.0, 35.2, 60.0, 100.5, 136.0, 158.0, 171.6], tt
assert wue == [172.0, 168.0, 162.0, 155.0, 148.0, 130.0, 109.0, 105.0, 102.0, 100.0], wue
wue[tt.index(60.0)] = 118.0
wue[tt.index(100.5)] = 105.0
wue[tt.index(136.0)] = 104.0
set_array('wueBins', wue)

# 70. Tune comment for tune 19a (documentation only; the ECU never reads it): step 68's text plus the warm-up trim.
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="19a: 6500 rpm limit, launch control ON (clutch, 4000 rpm), knock retard ON (Safe Mode, max 10 deg), spark 1-2 deg lower at 65 kPa and up from 2000 rpm, 2 deg more at 1500-2000 rpm and 75-95 kPa, cruise fuel trim, warm-up fuel 1-9 % lower at 60-136 F"', t, count=1)
assert _kc == 1

# 71. CAN REALTIME DATA BROADCAST for the owner's CANchecked gauge (tune 19b): `can_outpc_gp00_master` Off -> On and 47 of the 64 data groups on, at
#     20 / 10 / 5 / 1 Hz. The owner 12-19: "create a new tune, I need my canchecked gauge to receive can bus data. Open as much data to the gauge as possible".
#     Nothing in the tune sent any CAN data before (every can_outpc group, every can_bcast and the dash broadcast were Off); the CAN port itself was already
#     enabled (`can_enable_on` On, 500k, base identifier `can_outpc_msg` 1520 = 0x5F0, 29-bit MegaSquirt CAN Off) and all of that stays.
#     Sources: CANchecked's "Connection Guide Megasquirt/KDFI/UMC" v0.2 (canchecked.de): choose S-MS3.TRI on the display; in TunerStudio "CAN-Bus/Testmodes ->
#     CAN Realtime Data Broadcasting" switch broadcasting On at base 1520, "tick all desired sensors in the available CAN Realtime Data Broadcasts", the screenshot
#     shows 500k master enable and groups 00-09 and 11 On. The Megasquirt CAN realtime data broadcast document (msextra.com, 2016-02-17): 11-bit identifiers, base
#     identifier + group number, big-endian, 500 kbit/s, "the user can enable/disable groups of 8 bytes of data". The MS3 1.6.1 INI (`can_outpc_gp00..63`, rates
#     Off/1/2/5/10/20/50/100 Hz per group; its help: "pick an appropriate rate ... no benefit in transmitting slow changing data at a high rate").
#     What the gauge reads: CANchecked's S-MS3.TRI (MFD15 Gen2) and S-MS3-G/M/I.TRI (MFD28/32 Gen2), 55 sensor rows each, decode the identifiers 0x5F0 0x5F1 0x5F2
#     0x5F3 0x5F4 0x5F6 0x5FD 0x5FE 0x5FF 0x601 0x606 0x607 0x60F 0x611 0x61A 0x624 = groups 0 1 2 3 4 6 13 14 15 17 22 23 31 33 42 52: rpm and injector pulse width,
#     spark advance and AFR target, baro / MAP / MAT / coolant, TPS and battery, EGO correction, VE, generic sensors 1-10, boost target and duty, EGT 1-8, AFR
#     (group 31), gear, vehicle speed (VSS1) and knock retard. Those 16 groups are ON in every case, even where this car has no sensor (they read 0), so the
#     gauge never waits for a frame it expects. The file ships with only those rows: to put anything else on a page (VVT angle, launch, per-cylinder knock, ...) the
#     owner adds sensors with the identifier 1520 + group in CANchecked's DSS; the data is on the bus either way.
#     "As much data as possible": everything else the car really produces is ON too (47 groups: all of 0-18, 22, 23, 28-31, 33, 34, 38, 42-48, 50-60, plus 63), at a
#     rate that matches how fast the data moves: 20 Hz for groups 0 1 2 3 31 (rpm, pulse width, spark, AFR target, MAP, MAT, CLT, TPS, battery, AFR), 10 Hz for
#     4 6 7 9 18 33 42 44 45 46 48 50 52 57 (corrections, VE, dwell, injector pulse widths, gear and idle PWM, speed, VVT angle / target / duty, per-cylinder
#     knock, launch, knock retard, spark components), 5 Hz for 5 8 10 11 12 28 29 34 38 43 47 51 54 55 56 58 59 60 (status, corrections, idle target, sync counters, ports, loop
#     time, retards, table spark), 1 Hz for 13 14 15 16 17 22 23 30 53 63 (generic sensors, ECU temperature (generic sensor 16 is "ECU temp" in this tune), boost,
#     EGT, accelerometer, fuel sensors, generic closed loop: constant or zero here). 17 groups stay OFF because they can only hold zeros: PWseq cylinders 5-16
#     (19 20 21), EGT 9-16 (24 25), AFR 9-16 (32), EGO voltage 5-16 (35 36 37), EGO correction 5-16 (39 40 41), knock cylinders 9-16 (49) on a four-cylinder engine,
#     and the hardware this tune has switched off: nitrous (26: N2Oopt_2 and _3 Off), CAN PWM inputs (27: `enable_pollPWM` Disable), GPS (61 62: `can_poll2_gps` Off).
#     Load: 340 frames per second (5 x 20 + 14 x 10 + 18 x 5 + 10 x 1 Hz), an 8-byte standard CAN frame is 108 bits before stuffing, 130 worst case, so at most 44 kbit/s =
#     8.8 % of the 500 kbit/s bus. ECU side before the change (logs 12-18 16:04, 12-19 09:01 and 09:33, no data sent): 'CAN error count' 0 and 'CAN error bits' 0 in
#     every sample, 'Mainloop time' median 458 us at rpm 0, 900-960 us from 500 to 5000 rpm, 1051 us above 5000 rpm, maximum 1186 us (the INI gauge marks 1000 us as its
#     warning level). Whether sending 340 frames per second moves that is NOT known: no log with data on the bus exists. Check on the first log with the gauge connected:
#     'CAN error count' and 'CAN error bits' stay 0, 'Mainloop time' stays within 15 % of the numbers above, and starts and idle read as before. If the main loop
#     grows or the error counter runs, drop the groups to the 16 the gauge reads (the 1 Hz and 5 Hz groups first).
#     Not changed: baud rate 500k (the display's CAN speed must be 500 kbit/s too), base identifier 1520, 29-bit MegaSquirt CAN Off (not needed; CANchecked does not use it),
#     the simplified dash broadcast (`dashbcast_opta1` Off: base 1512, not read by S-MS3.TRI), the OEM-style broadcasts (`can_bcast1_*`, `can_bcast2_*` Off), the CAN
#     receive and polling options. Wiring, termination and the display's own settings are not in the tune: the guide says the ECU already has a 120 ohm terminator and the
#     display's own (Menu -> TRI File -> CanTerm) is on by default, only two are allowed on the bus. Not tested on the car. Revert: `can_outpc_gp00_master` Off.
_can_on = {0: '20Hz', 1: '20Hz', 2: '20Hz', 3: '20Hz', 31: '20Hz'}
_can_on.update({g: '10Hz' for g in (4, 6, 7, 9, 18, 33, 42, 44, 45, 46, 48, 50, 52, 57)})
_can_on.update({g: '5Hz' for g in (5, 8, 10, 11, 12, 28, 29, 34, 38, 43, 47, 51, 54, 55, 56, 58, 59, 60)})
_can_on.update({g: '1Hz' for g in (13, 14, 15, 16, 17, 22, 23, 30, 53, 63)})
assert len(_can_on) == 47 and not set(_can_on) & {19, 20, 21, 24, 25, 26, 27, 32, 35, 36, 37, 39, 40, 41, 49, 61, 62}
for _n, _old in (('can_enable_on', '"On"'), ('can_enable_alcan', '"Off"'), ('can_enable_baud', '"500k"'), ('can_outpc_msg', '1520.0'), ('can_outpc_gp00_master', '"Off"'),
                 ('can_poll2_gps', '"Off"'), ('enable_pollPWM', '"Disable"'), ('N2Oopt_2', '"Off"'), ('N2Oopt_3', '"Off"'), ('dashbcast_opta1', '"Off"')):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>%s</constant>' % (_n, re.escape(_old)), t), (_n, _old)
set_scalar('can_outpc_gp00_master', '"On"')
for _g in range(64):
    _n = 'can_outpc_gp%02d' % _g
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>"Off"</constant>' % _n, t), _n
    if _g in _can_on: set_scalar(_n, '"%s"' % _can_on[_g])

# 72. Tune comment for tune 19b (documentation only; the ECU never reads it): the 19a text, shortened, plus the CAN broadcast.
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="19b: 6500 rpm limit, launch ON, knock retard ON (max 10 deg), spark and cruise fuel trims, warm-up fuel 1-9 % lower, CAN realtime broadcast ON (500k, base 1520, 47 groups) for the CANchecked gauge"', t)
assert _kc == 1

# 73. CAN broadcast trimmed to what the owner's gauge reads (tune 19c). The owner 12-19: "Check the can tune settings. Ensure they match what my gauge is supposed to
#     receive. And speed up the refresh rate on my gauge". The gauge file gauge/S-MS3-NB2.TRI reads 21 groups: 0 1 2 3 4 6 10 13 14 15 17 22 23 31 33 42 44 45 46 48 52
#     (CANchecked's 16 plus 10, 44, 45, 46, 48 for the appended rows). 19b had 47 groups on (340 frames/s); the other 26 were read by nothing. The 12-19 15:02 log
#     with 19b: 'Mainloop time' 1183-1210 us median (before 902-944; INI warning level 1000 us), 'CAN error bits' 2048 from the first second.
#     Rates: AFR (group 31) 50 Hz, rpm/pulse width/spark/targets (0 2 3) 20 Hz, 1 4 44 45 46 48 10 Hz, 6 10 33 42 52 5 Hz, slow sensors 1 Hz = 201 frames/s.
#     The main-loop effect is an estimate (about 0.76 us per frame/s, 19b: +260 us), NOT measured: check 'Mainloop time' and 'CAN error count' on the first log.
_can73 = {31: '50Hz'}
_can73.update({g: '20Hz' for g in (0, 2, 3)})
_can73.update({g: '10Hz' for g in (1, 4, 44, 45, 46, 48)})
_can73.update({g: '5Hz' for g in (6, 10, 33, 42, 52)})
_can73.update({g: '1Hz' for g in (13, 14, 15, 17, 22, 23)})
assert len(_can73) == 21
for _g in range(64):
    _n = 'can_outpc_gp%02d' % _g
    if _g in _can_on:
        assert re.search(r'<constant[^>]*\bname="%s"[^>]*>"%s"</constant>' % (_n, _can_on[_g]), t), _n
    else:
        assert re.search(r'<constant[^>]*\bname="%s"[^>]*>"Off"</constant>' % _n, t), _n
    set_scalar(_n, '"%s"' % _can73.get(_g, 'Off'))

# 74. Tune comment for tune 19c (documentation only).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="19c: 6500 rpm limit, launch ON, knock retard ON (max 10 deg), spark and cruise fuel trims, warm-up fuel 1-9 % lower, CAN realtime broadcast ON (500k, base 1520, 21 groups the gauge reads, AFR 50 Hz)"', t)
assert _kc == 1

# 75. Drop the CAN groups that carry nothing on this car (tune 19d). The owner 12-19: "Remove the unnecessary data that is flowing to the gauge from the ECU".
#     Checked in the tune: the ten generic sensors (`sensor01_source`..`sensor10_source` all Off) feed groups 13 14 15; no EGT (`egt_num` Off) feeds 22 and 23;
#     boost control is Off (`boost_ctl_settings_on` Off, naturally aspirated) so group 17 (boost target and duty) is empty; `gear_method` Off so group 33 (gear) is empty.
#     Those 7 groups were sent at 1 Hz (13 14 15 17 22 23) and 5 Hz (33) only because the gauge's TRI file has rows for them; the gauge would show zeros.
#     The 14 groups left: 0 1 2 3 4 6 10 31 42 44 45 46 48 52 = 190 frames/s (19c 201). The gauge's TRI rows for the dropped groups stay in the file (pages point at rows
#     by position) and read nothing. Nothing that was shown with a real value is removed. If a sensor, EGT or boost control is added later, turn its group back on.
_off75 = (13, 14, 15, 17, 22, 23, 33)
for _n, _old in (('sensor%02d_source' % _i, '"Off"') for _i in range(1, 11)):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>%s</constant>' % (_n, re.escape(_old)), t), _n
for _n, _old in (('egt_num', '"Off"'), ('boost_ctl_settings_on', '"Off"'), ('gear_method', '"Off"')):
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>%s</constant>' % (_n, re.escape(_old)), t), _n
for _g in _off75:
    _n = 'can_outpc_gp%02d' % _g
    assert re.search(r'<constant[^>]*\bname="%s"[^>]*>"%s"</constant>' % (_n, _can73[_g]), t), _n
    set_scalar(_n, '"Off"')

# 76. Tune comment for tune 19d (documentation only).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="19d: 6500 rpm limit, launch ON, knock retard ON (max 10 deg), spark and cruise fuel trims, warm-up fuel 1-9 % lower, CAN realtime broadcast ON (500k, base 1520, 14 groups with data, AFR 50 Hz)"', t)
assert _kc == 1

# 77. COLD REV LIMIT REMOVED (tune 20a). The owner 12-20: "When the engine is cold the redline is about 4k rpm ... Let's go ahead and get rid of that cold rev limit.
#     That isn't needed. This is a stock Miata engine." The coolant-based hard limit `RevLimRpm1` (step 4, fuel cut) was 4000/4500/5000/5500/6000/6500/6500/6500 rpm
#     at 32/68/100/120/140/160/180/200 F; logs 12-18 16:04: highest rpm 4368 below 100 F coolant, 5183 at 100-130 F, 6495 above 130 F (the curve at work).
#     Now every point is 6500 = `RevLimNormal2` (step 65), so the only limit left is the normal one. `RevLimCLTbased` stays On with a flat curve (no option change).
#     Cost: no cold-engine protection from the limiter; the owner's decision. Revert: 4000/4500/5000/5500/6000/6500/6500/6500.
assert get_array('RevLimRpm1') == [4000.0, 4500.0, 5000.0, 5500.0, 6000.0, 6500.0, 6500.0, 6500.0]
assert get_array('RevLimNormal2') == [6500.0]
set_array('RevLimRpm1', [6500.0] * 8)

# 78. FLAT-FOOT SHIFTING ON (tune 20a). The owner 12-20: "enable flat foot shifting". `launch_opt_on` "Launch" -> "Launch/Flatshift" (INI: "Flat shift is used on manual
#     gearboxes for full throttle shifts with a clutch switch to engage the limiter"). It uses the same clutch input as launch (`launch_opt_pins` Digital Switched In 1,
#     AMP MM0105: clutch signal; the 12-14 14:54 log shows it dropping at 128 of 149 gear changes), the same throttle arm (`launch_tps` 20 %), limiter type (`launchlimopt`
#     fuel cut, catalyst-safe like step 4) and soft zone (`launch_sft_zone` 200 rpm). Flat shift settings (INI dialog "Flat Shift ..."), which were AMP defaults:
#       `flats_minvss` 29.97 -> 10.07 mph (45 x 0.22369): "Disable Flat-Shift When VSS1 Below". At 30 mph a 1-2 shift (6000 rpm in 1st is about 28 mph, 211 rpm per mph) could never flat-shift.
#         10 mph is above the launch lock-out (4.92 mph) so launch and flat shift do not overlap; 10 mph is my choice, not a sourced value.
#       `flats_hrd` 4200 -> 6000 rpm: the rpm held while the clutch is down and the throttle is open. 4200 would have cut the engine at every shift above 4200 rpm. 6000 is 500 rpm under
#         the 6500 limiter; the 12-18 log shows the retard ramp starts about 6400, so 6000 is just under it. My choice, adjust in 250 rpm steps from logs.
#       `flats_arm` 3000 rpm (above idle, separates a flat shift from launch) and `flats_deg` 5 deg (retard in the soft zone) stay.
#     It acts only with the clutch down, TPS above 20 %, VSS1 above 10 mph and rpm above 3000: normal part-throttle shifts never meet it, and below 5800 rpm the limiter does nothing
#     but retard inside its 200 rpm soft zone. Not seen on the car: check "Launch in" lights with the clutch pedal down and that rpm is held at 6000 on a full-throttle shift.
#     Needs a power cycle. Revert: launch_opt_on "Launch", flats_minvss 29.97446, flats_hrd 4200.
for _n, _old in (('flats_minvss', '29.97446'), ('flats_hrd', '4200.0'), ('flats_arm', '3000.0'), ('flats_deg', '5.0')):
    _m = re.search(r'<constant[^>]*\bname="%s"[^>]*>([^<]*)</constant>' % _n, t); assert _m and _m.group(1) == _old, (_n, _m and _m.group(1))
if os.environ.get('NB2_LAUNCH') != '0':
    assert re.search(r'<constant[^>]*\bname="launch_opt_on"[^>]*>"Launch"</constant>', t)
    set_scalar('launch_opt_on', '"Launch/Flatshift"')
    set_scalar('flats_minvss', '10.06605')
    set_scalar('flats_hrd', '6000.0')

# 79. Tune comment for tune 20a (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="20a: 6500 rpm limit at every coolant temperature, launch ON, flat shift ON (6000 rpm, above 10 mph), knock retard ON (max 10 deg), spark and cruise fuel trims, CAN realtime broadcast ON (14 groups, AFR 50 Hz)"', t)
assert _kc == 1

# 80. LAUNCH LIMIT 4000 -> 4500 rpm (tune 20b). The owner 12-20: "increase the launch control rpm. it bogs a bit at its current settings". Step 50 set 4000 rpm as a
#     starting point and said: "adjust in 250 rpm steps from launch logs (bog: up; wheelspin: down)". No launch log exists, so this is the owner's report only: +500 rpm
#     (two steps) because a bog means the engine sits below its torque on the limiter. 4500 is my choice, not a measured value. The soft zone (200 rpm) now starts at 4300 rpm
#     with spark retarded to 3 deg, as before. Still under the flat 6500 curve (step 77), so it never raises a limit. Flat shift (step 78) has its own limit and is untouched.
#     Revert: 4000. If it still bogs, go to 5000 (AMP's original); if it spins the wheels, back down 250.
assert get_array('launch_hrd_lim') == [4000.0]
set_scalar('launch_hrd_lim', '4500.0')

# 81. Tune comment for tune 20b (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="20b: 6500 rpm limit at every coolant temperature, launch ON (4500 rpm), flat shift ON (6000 rpm, above 10 mph), knock retard ON (max 10 deg), spark and cruise fuel trims, CAN realtime broadcast ON (14 groups, AFR 50 Hz)"', t)
assert _kc == 1

# 82. LAUNCH LIMIT 4500 -> 5000 rpm (tune 20c). The owner 12-20, after 20b: "on the launch as i'm aggressively pulling the clutch. just seems too low of a rpm". The bog is
#     at the clutch dump, so the limit is under the rpm the engine needs to pull the car away. 5000 rpm is AMP's own base value (step 50 replaced it with 4000 as a cautious start).
#     No launch log exists: the owner's report only; 5000 is not a measured optimum. Soft zone 200 rpm (retard to 3 deg from 4800), fuel cut, unchanged. Still under the flat 6500
#     curve and the 6000 rpm flat-shift limit. A harder clutch dump at 5000 loads the clutch and gearbox more (the owner's call). Revert: 4500 (20b) or 4000 (20a).
assert get_array('launch_hrd_lim') == [4500.0]
set_scalar('launch_hrd_lim', '5000.0')

# 83. Tune comment for tune 20c (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="20c: 6500 rpm limit at every coolant temperature, launch ON (5000 rpm), flat shift ON (6000 rpm, above 10 mph), knock retard ON (max 10 deg), spark and cruise fuel trims, CAN realtime broadcast ON (14 groups, AFR 50 Hz)"', t)
assert _kc == 1

# 84-86. RE-EVALUATION (tune 21a). The owner 12-21: "reevaluate this tune". Three of the values set in steps 56 and 78 do not survive a check against the owner's own logs and AMP's manual.
# 84. FLAT SHIFT CORRECTED: step 78 set 6000 rpm, 10 mph and left the arming rpm at 3000.
#     `flats_hrd` 6000 -> 5200. The engine has to FALL to the next gear's rpm during a shift. Logged shifts from above 4500 rpm (12-16, 12-17, 12-18; clutch low about 0.5-1.6 s) land at about 3300-4700 rpm, and from
#       6400 rpm the gear ratios (211/124/85/64 rpm per mph) give 3760 / 4390 / 4820. Holding 6000 means releasing the clutch 1300-2200 rpm too high. 5200 keeps the 200 rpm soft zone (from 5000) above every
#       landing rpm of 1-2, 2-3 and 3-4, so the limiter is not cutting while the clutch bites (the clutch switch stays "pressed" while it slips: 12-18 335 s, still low at 13 mph). AMP's 4200 would cut there.
#     `flats_minvss` 10.07 -> 20.13 mph (90 x 0.22369). On the logged 12-18 launch the switch was still "pressed" past 10 mph, so 10 mph could switch flat shift on in the middle of a launch. The logged high-rpm 1-2 shifts are at 26-32 mph.
#     `flats_arm` 3000 -> 4875 rpm: AMP MS3Pro 1.6.1 manual 7.8.11.1: "set the flat shift arming rpm to say 3/4 or your max rpms" (0.75 x 6500).
#     Not seen on the car. Revert: 6000 / 10.06605 / 3000, or launch_opt_on "Launch" for no flat shift.
for _n, _old, _new in (('flats_hrd', 6000.0, '5200.0'), ('flats_minvss', 10.06605, '20.13210'), ('flats_arm', 3000.0, '4875.0')):
    assert get_array(_n) == [_old], (_n, get_array(_n))
    set_scalar(_n, _new)

# 85. AFR SAFETY WAIT 0.5 -> 1.5 s. The launch and flat-shift limiters cut FUEL, and with no fuel the wideband reads 18 at 80 kPa: exactly what the AFR safety (step 56: above 70 kPa and 2500 rpm, target + 1.0,
#     for 0.5 s) treats as a dangerous lean condition; it then kills spark and fuel until the throttle is under 20 %. Logs 12-18 16:04, 12-19 09:01 and 09:33: the "AFR Warn" status bit came on in all launch-limiter
#     holds and stayed on up to 0.51 s at a time, against the 0.5 s limit (no shutdown yet). A flat shift from 6300 to 5200 rpm is about 0.65 s of continuous fuel cut (rpm falls about 1700 rpm/s in the logged cuts), so 0.5 s would
#     be expected to trip. 1.5 s still catches a failing pump or regulator, 1 s later than before. Revert: 0.5.
assert get_array('maxafr_en_time') == [0.5]
set_scalar('maxafr_en_time', '1.5')

# 86. Tune comment for tune 21a (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="[^"]*"', 'tuneComment="21a: 6500 rpm limit at every coolant temperature, launch ON (5000 rpm), flat shift ON (5200 rpm, above 20 mph), AFR safety wait 1.5 s, knock retard ON (max 10 deg), CAN realtime broadcast ON (14 groups, AFR 50 Hz)"', t)
assert _kc == 1

# 87. LIGHT-CRUISE FUEL, THIRD PASS (tune 21b; B11). The owner 12-21: "Fix what needs fixed". Needed VE = logged VE1 x AFR/target x EGO from the 12-16, 12-17 and 12-18 drives (warm, steady, throttle open, no accel
#     enrichment, wideband shifted 3 samples; 4,575 samples), fitted to the table with the same bilinear weights the ECU uses, against 21a: 40-45 kPa x 2000-3100 rpm, 50 and 60 kPa x 2000 rpm and 35 kPa x 3100 rpm are
#     6-11 % rich; 30 kPa x 2600 rpm is 5-9 % lean. Each change is the fitted value, cut at most 8 % and raised at most 5 %. Left alone: cells under 60 samples of weight (70 kPa x 2000, 30 kPa x 2000), 50-70 kPa x 2600-3700
#     (within 3 %), idle, 80 kPa and up (full throttle), 15/25 kPa coast. Revert: the old values below.
_ve87 = get_array('veTable1'); _r87 = get_array('frpm_table1'); _m87 = get_array('fmap_table1')
_ch87 = {(30, 2600): (47.6, 50.0), (35, 3100): (56.8, 53.4), (40, 2000): (63.3, 59.2), (40, 2600): (67.1, 62.9), (40, 3100): (67.6, 62.2), (45, 2000): (69.2, 64.2), (45, 2600): (70.8, 65.3),
         (45, 3100): (64.4, 60.7), (50, 2000): (66.2, 60.9), (60, 2000): (73.3, 67.4)}
for (_m, _r), (_o, _n) in _ch87.items():
    _i = _m87.index(float(_m)) * 16 + _r87.index(float(_r)); assert _ve87[_i] == _o, (_m, _r, _ve87[_i])
    _ve87[_i] = _n
set_array('veTable1', _ve87)

# 88. Tune comment for tune 21b (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="21a: ', 'tuneComment="21b: light-cruise fuel trim, ', t)
assert _kc == 1

# 89. MATCH THE CAR (tune 26a). The owner 12-26: "build the 36 tooth wheel tune". CurrentTune of 12-23 and 12-25 is 21b with two settings changed after loading: `flats_arm` 3000 (step 84 had 4875; the clutch is pressed at about
#     4800 rpm in the logged shifts, so 4875 could miss a flat shift) and `knk_hirpm` 6500 (knock control up to the limiter). Both are carried so loading a new file does not undo them. Revert: 4875 / 6000.
for _n, _old, _new in (('flats_arm', 4875.0, '3000.0'), ('knk_hirpm', 6000.0, '6500.0')):
    assert get_array(_n) == [_old], (_n, get_array(_n))
    set_scalar(_n, _new)

# 90. FLYIN' MIATA 36-2 WHEEL, second commissioning file (only with NB2_WHEEL36=1, on top of step 63's decoder and fixed 10 deg). Two corrections to step 63:
#     `triggerOffset` 10.0 -> 0.0: the MegaSquirt hardware guides (MS3X/V3.0 1.3 and MS3base/V3.57 1.4, both section 6.37 "Miata 36-2") say "Trigger angle/offset = 0 (adjust with strobe)". Owner reports for the Flyin' Miata wheel
#       in this mode (miataturbo.net thread 110082, read as search extracts only) ended at about 2.2 and 0.2. The 10 belongs to the 4-tooth wheel. 0 is a START value: the timing light decides.
#     VVT held at rest: `vvt_opt1_tst` "Off" -> "VVT1" with `vvt_test_duty` 0, and `vvt_min_ang1` / `vvt_max_ang1` 264.6 / 310.1 -> 0 / 0. This is AMP manual 7.6.14's own set-up ("Leave the min/max cam angles as zero for now ... Use the test
#       mode ... observe the swing"). The old range was measured on the old decoder; if the rest angle differs, the controller would chase a wrong number. With 0/0 the "VVT 1 angle" gauge shows the raw rest angle to enter afterwards.
#     `ICIgnCapture` stays "Falling Edge". Sources conflict: AMP's manual says "Rising Edge" for this mode, but it says the same for "Miata 99-05", where AMP's own MM0105 base tune and this car run on "Falling Edge" with the same sensor and input;
#       the hardware guide says use the edge that is stable. The light at idle and 3000 rpm shows a wrong edge (drift). Not seen on the car.
#       Resolved 12-26: Flyin' Miata's instructions (04-95400 p. 3) use Rising at the sensor for the NB crank and cam; the MS3Pro inverts (AMP manual 4.3, 5.3; cam line rests low at the processor in the 12-25 composite log), so that is "Falling Edge" here.
#     Afterwards (next tune): measured offset, "Use Table", test mode "Off", min = rest angle, max = rest + 45.5 (the span measured on this engine). Revert: 10.0 / "Off" / 264.6 / 310.1.
if os.environ.get('NB2_WHEEL36') == '1':
    assert get_array('triggerOffset') == [10.0] and get_array('vvt_min_ang1') == [264.6] and get_array('vvt_max_ang1') == [310.1] and get_array('vvt_test_duty') == [0.0]
    set_scalar('triggerOffset', '0.0')
    set_scalar('vvt_opt1_tst', '"VVT1"')
    set_scalar('vvt_min_ang1', '0.0')
    set_scalar('vvt_max_ang1', '0.0')

# 91. Tune comment for tune 26a (documentation only; the ECU never reads it).
t, _kc = re.subn(r'tuneComment="21b: ', 'tuneComment="26a 36-TOOTH WHEEL ONLY, fixed 10 deg for timing light, NOT FOR DRIVING: ' if os.environ.get('NB2_WHEEL36') == '1' else 'tuneComment="26a: ', t)
assert _kc == 1

# 92-94. ROAD TUNE FOR THE 36-TOOTH WHEEL (tune 26b; now the DEFAULT build. NB2_WHEEL36=1 = the 26a set-up file, NB2_WHEEL36=0 = the old 4-tooth wheel). The owner 12-26: "started like oem, moved the timing by 5 degrees. Lets finish this
#     tune up for the road now".
# 92. WHEEL SETTINGS MEASURED ON THE CAR. `spk_mode0` "Miata 36-2"; `triggerOffset` 5.0 (CurrentTune 12-25 22:02, set with the timing light); `ICIgnCapture` "Falling Edge" unchanged. Timing back on the table (`timing_flags` stays "Use Table").
#     VVT control back on (test mode "Off"): `vvt_min_ang1` 264.6 -> 263.6 = the rest angle on the new decoder with offset 5.0 (log 12-25 21:58, n 847, 5th-95th percentile 263.4-263.7; 258.6 before the offset was moved), `vvt_max_ang1`
#       310.1 -> 309.1 (same 45.5 deg span as measured on this engine). The two starts in that log: fire 0.98 and 0.93 s, lost-sync count 0. Revert to the 4-tooth wheel only with the wheel itself.
# 93. LEFTOVER CRUISE FUEL (B11). Needed VE / 21b table, warm steady cruise, 12-16 + 12-18 + 12-25: 30 kPa x 2600 1.067 (n 116, all three drives lean), 40 x 3100 0.950 (n 124, all three rich), 60 x 2000 0.954 (n 141, two drives), 70 x 3700 0.937
#     (n 98, nearly all from 12-25, so cut 4 % only; its neighbour 60 x 3700 reads 0.947). Left alone: everything within 4 %, 30 x 2000 and 60 x 3700 (under 60 samples), 80 kPa and up. Revert: the old values below.
if os.environ.get('NB2_WHEEL36', '2') not in ('0', '1'):
    assert get_array('triggerOffset') == [10.0] and get_array('vvt_min_ang1') == [264.6] and get_array('vvt_max_ang1') == [310.1]
    assert re.search(r'<constant[^>]*\bname="spk_mode0"[^>]*>([^<]*)<', t).group(1) == '"Miata 99-05"'
    set_scalar('spk_mode0', '"Miata 36-2"')
    set_scalar('triggerOffset', '5.0')
    set_scalar('vvt_min_ang1', '263.6')
    set_scalar('vvt_max_ang1', '309.1')
    _ve93 = get_array('veTable1')
    for (_m, _r), (_o, _n) in {(30, 2600): (50.0, 52.5), (40, 3100): (62.2, 59.4), (60, 2000): (67.4, 64.4), (70, 3700): (78.5, 75.4)}.items():
        _i = _m87.index(float(_m)) * 16 + _r87.index(float(_r)); assert _ve93[_i] == _o, (_m, _r, _ve93[_i])
        _ve93[_i] = _n
    set_array('veTable1', _ve93)
    # 94. Tune comment for tune 26b (documentation only; the ECU never reads it).
    t, _kc = re.subn(r'tuneComment="26a: ', 'tuneComment="26b 36-TOOTH WHEEL ONLY, road tune: ', t)
    assert _kc == 1

    # 95. FLAT-FOOT SHIFTING OFF (tune 26c). The owner 12-26: "turn off flat foot shift". `launch_opt_on` "Launch/Flatshift" -> "Launch"; launch control unchanged (5000 rpm, standing still). The flat-shift values stay stored and are inert.
    #     On 26b it worked (22:09 drive, 14 activations, up to 1.14 s): a preference, not a fault. With the clutch in and the foot down the engine now runs to the 6500 rpm limiter. Needs a power cycle. Revert: "Launch/Flatshift".
    assert re.search(r'<constant[^>]*\bname="launch_opt_on"[^>]*>"Launch/Flatshift"</constant>', t)
    set_scalar('launch_opt_on', '"Launch"')
    # 96. Tune comment for tune 26c (documentation only; the ECU never reads it).
    t, _kc = re.subn(r'tuneComment="26b (.*?)flat shift ON \(5200 rpm, above 20 mph\)', r'tuneComment="26c \1flat shift OFF', t)
    assert _kc == 1

    # 97. OPEN-THROTTLE FUEL NEAR 2000 RPM (tune 26d, B17). The owner 12-31: "investigate 2k rpm it is jumpy when throttle on". 12-31 08:38 drive: 46 throttle openings from closed at 1400-2700 rpm in gear, most of them deep;
    #     with accel enrichment over for 0.5 s the mixture still reads 0.84 of target (AFR about 9-11 against 13). The 70 and 80 kPa x 2000 cells are step 27's raise (12-02, bad-coil log); every later pass trimmed the cells around them.
    #     Needed VE (logged VE1 x AFR/target x EGO, enrichment off 0.6 s, MAP steady; 8 drives 12-14..12-31, n=6046): 70x2000 71.7 (n 77), 80x2000 76.3 (n 185), 80x2600 78.0 (n 306), 80x1400 67.1 (n 11, 2 drives), 70x1400 from its neighbours.
    #     Set slightly above the need. Replay, 74-90 kPa x 1800-2300 rpm: 0.800/0.832/0.854/0.806 -> 0.960/1.022/1.000/0.987. Same drives as the fit. Revert: the old values below.
    _ve97 = get_array('veTable1')
    for (_m, _r), (_o, _n) in {(70, 1400): (73.5, 68.5), (70, 2000): (89.8, 74.0), (80, 1400): (81.6, 72.0), (80, 2000): (96.3, 76.5), (80, 2600): (88.5, 80.0)}.items():
        _i = _m87.index(float(_m)) * 16 + _r87.index(float(_r)); assert _ve97[_i] == _o, (_m, _r, _ve97[_i])
        _ve97[_i] = _n
    set_array('veTable1', _ve97)
    # 98. Tune comment for tune 26d (documentation only; the ECU never reads it).
    t, _kc = re.subn(r'tuneComment="26c 36-TOOTH WHEEL ONLY, road tune: ', 'tuneComment="26d 36-TOOTH WHEEL ONLY, road tune: open-throttle fuel near 2000 rpm corrected, ', t)
    assert _kc == 1

# 6. File hygiene so TunerStudio loads without warnings:
#    the source file stored the degree sign as UTF-8 (C2 B0) inside an ISO-8859-1 file -> TunerStudio saw "Â°F"
t = t.replace('\u00c2\u00b0', '\u00b0')
#    axis tables whose unit follows the AFR load option are now % of barometer
for n in ('amap_table1', 'amap_table2', 'ego_auth_loads'):
    t, k = re.subn(r'(<constant[^>]*\bname="%s"[^>]*\bunits=")kPa(")' % n, r'\1%Baro\2', t)
    assert k == 1, n
open(dst, 'wb').write(t.encode('latin-1'))
print("written", dst)
