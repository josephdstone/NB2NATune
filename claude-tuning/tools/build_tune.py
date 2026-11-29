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

# 11. Cold-start afterstart enrichment length (0/25/50/75 F only): Joe set these in TunerStudio on 11-28 at 21:26.
#     Evidence: the 21:13 start (69 F, old counts, ASE 6.9 s) ran 16.5 AFR (1.13 x target) within 1.5 s of ASE
#     ending; the 21:43 start (84 F, new counts, ASE 9.7 s) stayed at 1.02 x target there. One start each.
cnt = get_array('aseCntTable')
for temp, c_new in ((0.0, 520), (25.0, 520), (50.0, 520), (75.0, 500)):
    cnt[ax.index(temp)] = c_new
set_array('aseCntTable', cnt)

# 6. File hygiene so TunerStudio loads without warnings:
#    the source file stored the degree sign as UTF-8 (C2 B0) inside an ISO-8859-1 file -> TunerStudio saw "Â°F"
t = t.replace('\u00c2\u00b0', '\u00b0')
#    axis tables whose unit follows the AFR load option are now % of barometer
for n in ('amap_table1', 'amap_table2', 'ego_auth_loads'):
    t, k = re.subn(r'(<constant[^>]*\bname="%s"[^>]*\bunits=")kPa(")' % n, r'\1%Baro\2', t)
    assert k == 1, n
open(dst, 'wb').write(t.encode('latin-1'))
print("written", dst)
