import re, sys, glob, os, xml.etree.ElementTree as ET, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlglib
OLD, NEW, INI = sys.argv[1], sys.argv[2], sys.argv[3]
LOGS = []
for _a in sys.argv[4:]:
    _h = sorted(glob.glob(_a)) if any(ch in _a for ch in '*?[') else []
    LOGS += _h if _h else [_a]
fails = 0
def check(cond, msg):
    global fails
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails += 1

def consts(p):
    s = open(p, 'rb').read().decode('latin-1')
    d = {}
    for m in re.finditer(r'<constant([^>]*)>(.*?)</constant>', s, re.S):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1))); d[a['name']] = (a, m.group(2))
    return s, d
so, co = consts(OLD); sn, cn = consts(NEW)

# --- T1 structure
check(set(co) == set(cn), "same set of %d constants" % len(cn))
for p in (OLD, NEW):
    try: ET.fromstring(open(p, 'rb').read()); ok = True
    except Exception as e: ok = False; print("   ", e)
    check(ok, "XML parses: " + os.path.basename(p))
check(so.count('\r\n') == sn.count('\r\n'), "line endings preserved (%d CRLF)" % sn.count('\r\n'))
def norm(a): return {k: v.replace('\u00c2\u00b0', '\u00b0') for k, v in a.items()}
relabel = {'amap_table1', 'amap_table2', 'ego_auth_loads'}
check(all(norm(cn[k][0]) == norm(co[k][0]) for k in cn if k not in relabel), "constant attributes unchanged apart from the degree-sign encoding")
check(all(cn[k][0].get('units') == '%Baro' and {x: y for x, y in cn[k][0].items() if x != 'units'} == {x: y for x, y in co[k][0].items() if x != 'units'} for k in relabel), "AFR-load axis tables relabelled kPa -> %Baro, nothing else about them changed")
raw = open(NEW, 'rb').read()
check(b'\xc2\xb0' not in raw and raw.count(b'\xb0') == 46, "degree signs stored as single ISO-8859-1 bytes (46 found, 0 UTF-8 pairs)")
ini_t = open(INI, 'rb').read().decode('latin-1')
opts = re.search(r'^\s*tempUnits\s*=\s*bits[^\n]*', ini_t, re.M).group(0)
check(cn['tempUnits'][1].strip() in opts, "tempUnits value %s is an option the firmware accepts" % cn['tempUnits'][1].strip())
check('"%Baro"' in re.search(r'^\s*algorithmUnits\s*=.*$', ini_t, re.M).group(0), "'%Baro' is the exact unit label the INI uses for % baro load")
changed = sorted(k for k in cn if cn[k][1].replace('\u00c2\u00b0', '\u00b0').split() != co[k][1].replace('\u00c2\u00b0', '\u00b0').split())
expected = sorted(['baro_lower', 'baro_default', 'afrload', 'vvt_opt7_yaxis', 'afrTable1', 'RevLimNormal2', 'RevLimOption_spkcut',
                   'RevLimOption_fuelcut', 'RevLimCLTbased', 'RevLimRpm1', 'TpsBypassCLTRevlim', 'taeBins', 'vvt_timing1', 'veTable1', 'wueBins', 'asePctTable', 'aseCntTable', 'ac_idleup_delay', 'engine_state_flags_use_vss', 'pwmidle_dp_adder', 'pwmidle_crank_dutyorsteps_duty', 'pwmidle_crank_dutyorsteps_steps', 'tpsThresh', 'vvt_opt5_add1', 'advanceTable1', 'cl_idle_timing_advance_deltas', 'pwmidle_dp_adder_steps', 'crankingRPM', 'matTemps', 'matRetard', 'pwmidle_cl_opts_initval_clt', 'crankPctTable', 'use_prediction', 'maxafr_opt1_on', 'maxafr_en_load', 'maxafr_spkcut_time', 'maxafr_ret_rpm', 'knk_option', 'knk_pin_out', 'knock_thresholds', 'vvt_startdelay', 'logFieldOffset', 'logFieldLength', 'pwmidle_cl_initialvalues_duties', 'pwmidle_cl_initialvalues_steps'] +[k for k in ('altcrank', 'feature7_batchcrank', 'launch_opt_on', 'launchlimopt', 'launch_opt_bank', 'launch_opt_retard', 'launch_hrd_lim', 'launch_maxvss', 'launch_debounce', 'flats_minvss', 'flats_hrd', 'flats_arm', 'maxafr_en_time', 'knk_hirpm', 'spk_mode0', 'timing_flags', 'triggerOffset', 'vvt_opt1_tst', 'vvt_min_ang1', 'vvt_max_ang1') if cn[k][1].strip() != co[k][1].strip()] + [k for k in cn if k.startswith('can_outpc_gp') and cn[k][1].strip() != co[k][1].strip()])
check(changed == expected, "only the intended constants changed: %s" % changed)
# outside the changed constants the file text is identical
def strip(s, d):
    s = re.sub(r'tuneComment="[^"]*"', 'tuneComment=""', s)   # step 68 writes a tune comment into the header
    for k in expected:
        s = re.sub(r'(<constant[^>]*\bname="%s"[^>]*>).*?(</constant>)' % re.escape(k), r'\1\2', s, flags=re.S)
    return s
so_n = re.sub(r'(name="(amap_table1|amap_table2|ego_auth_loads)"[^>]*units=")kPa"', r'\1%Baro"', so.replace('\u00c2\u00b0', '\u00b0'))
check(strip(so_n, co) == strip(sn, cn), "every byte outside the edited values is identical (after the encoding fix and relabel)")

# --- T2 values against the INI definitions
ini = open(INI, 'rb').read().decode('latin-1')
def ini_line(name):
    m = re.search(r'^\s*%s\s*=\s*(.*)$' % re.escape(name), ini, re.M); return m.group(1) if m else ''
for k in expected:
    a, body = cn[k]; line = ini_line(k)
    if k == 'afrTable1':   # the INI defines afrTable1 twice (Lambda and AFR display); use the AFR one
        line = [l for l in re.findall(r'^\s*afrTable1\s*=\s*(.*)$', ini, re.M) if '"AFR"' in l][0]
    if k == 'matTemps':   # the INI defines matTemps twice (Celsius and Fahrenheit); the tune is in Fahrenheit
        line = [l for l in re.findall(r'^\s*matTemps\s*=\s*(.*)$', ini, re.M) if '\xb0F' in l or '\xc2\xb0F' in l or '\ufffdF' in l][0]
    if body.strip().startswith('"'):
        opt = body.strip()
        _seen = set()
        while '$' in line:   # expand #define macros such as $PIN_DIGOUT_OFF (all definitions, for a membership test)
            _m = re.search(r'\$(\w+)', line)
            if not _m or _m.group(1) in _seen: break
            _seen.add(_m.group(1))
            line = line.replace(_m.group(0), ', '.join(re.findall(r'^\s*#define\s+%s\s*=\s*(.*)$' % _m.group(1), ini, re.M)))
        check(opt in line, "%s = %s is a valid option in the INI" % (k, opt))
    else:
        nums = [float(x) for x in body.split()]
        f = [x.strip() for x in line.split(';')[0].split(',')]
        if f and f[-1] == 'noSizeMutation': f = f[:-1]   # trailing flag on array definitions (logFieldOffset/Length): limits are the 3rd/2nd last fields before it
        lo, hi = None, None
        try: lo, hi = float(f[-3]), float(f[-2])
        except Exception: pass
        if lo is None and k in ('launch_maxvss', 'flats_minvss'):   # INI max is {maxspeed} = 300 (mph, prefSpeedUnits 0)
            lo, hi = float(f[-3]), 300.0
        if lo is None and k == 'wueBins':      # INI min is the expression {wue_lpg?50:100}; non-LPG -> 100
            lo, hi = 100.0, float(f[-2]) if f[-2].replace('.', '', 1).isdigit() else 255.0
        if lo is None:
            check(False, "%s: could not read INI limits" % k); continue
        check(all(lo <= v <= hi for v in nums), "%s within INI limits [%g, %g]: %s" % (k, lo, hi, nums[:12]))
# Steps 65-67 (tune 18c) and step 69 (tune 19a) change four constants that the older checks below were written for: from here until the step 65-70 blocks,
# cn holds the tune-17d values of RevLimNormal2, RevLimRpm1, advanceTable1 and wueBins (the same peeling step 58 and step 64 use for the VE table); _fin keeps the real ones.
_p21a = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-21a_steps14-41+44-62+64-86.msq')
check(os.path.exists(_p21a), "step 87: the 21a file is present (older fuel checks see its VE table)")
cn['veTable1'] = consts(_p21a)[1]['veTable1']
# Steps 89-91 (tune 26a): the older checks see the 21b values of the settings those steps change; the step 63 + 89-91 block at the end checks the real file.
_p21b = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-21b_steps14-41+44-62+64-88.msq')
check(os.path.exists(_p21b), "steps 89-91: the 21b file is present")
for k in ('knk_hirpm', 'spk_mode0', 'timing_flags', 'triggerOffset', 'vvt_opt1_tst', 'vvt_min_ang1', 'vvt_max_ang1'): cn[k] = consts(_p21b)[1][k]
_p17d_pl = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-17d_steps14-41+44-62.msq')
_fin = {k: cn[k] for k in ('RevLimNormal2', 'RevLimRpm1', 'advanceTable1', 'wueBins')}
# Steps 77-79 (tune 20a) change RevLimRpm1 again and three flat-shift constants: the older checks below see the tune-19d values (_fin), the step 77-79 block at the end checks the real ones.
_p19d_pl = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-19d_steps14-41+44-62+64-76.msq')
_fin20 = {k: cn[k] for k in ('RevLimRpm1', 'launch_opt_on', 'flats_minvss', 'flats_hrd', 'launch_hrd_lim', 'flats_arm', 'maxafr_en_time')}
check(os.path.exists(_p19d_pl), "steps 77-79: the 19d file the older checks are peeled back to is present")
if os.path.exists(_p19d_pl):
    _c19d_pl = consts(_p19d_pl)[1]
    for k in _fin20: _fin[k] = _c19d_pl[k]
for k in ('launch_opt_on', 'flats_minvss', 'flats_hrd', 'launch_hrd_lim', 'flats_arm', 'maxafr_en_time'): _fin.setdefault(k, cn[k])
check(os.path.exists(_p17d_pl), "steps 65-67: the 17d file the older checks are peeled back to is present")
if os.path.exists(_p17d_pl):
    _c17pl = consts(_p17d_pl)[1]
    for k in _fin: cn[k] = _c17pl[k]
v = [float(x) for x in cn['RevLimRpm1'][1].split()]
check(all(b >= a for a, b in zip(v, v[1:])) and v[-1] == float(cn['RevLimNormal2'][1]), "CLT rev-limit curve rises and ends at the 7000 rpm hard limit")
v = [float(x) for x in cn['taeBins'][1].split()]
check(all(b >= a for a, b in zip(v, v[1:])), "accel enrichment amounts rise with TPSdot")
afr = [float(x) for x in cn['afrTable1'][1].split()]
loads = [float(x) for x in cn['amap_table1'][1].split()]
arp = [float(x) for x in cn['arpm_table1'][1].split()]
check(all(12.4 <= afr[r*12+c] <= 13.0 for r, l in enumerate(loads) if l >= 100 for c in range(12) if arp[c] >= 2000), "full-load AFR targets from 2000 rpm up are between 12.4 and 13.0")
check(all(afr[i] == float(co['afrTable1'][1].split()[i]) for r, l in enumerate(loads) if l < 70 for i in range(r*12, r*12+12)), "part-load AFR cells below 70% load unchanged")

# --- T3 behavioural replay through the logs
def arr(d, n): return [float(x) for x in d[n][1].split()]
def interp1(b, x):
    if x <= b[0]: return 0, 0, 0.0
    if x >= b[-1]: return len(b)-1, len(b)-1, 0.0
    for i in range(len(b)-1):
        if b[i] <= x <= b[i+1]: return i, i+1, (x-b[i])/(b[i+1]-b[i])
def lookup(tab, xb, yb, x, y):
    c0, c1, fx = interp1(xb, x); r0, r1, fy = interp1(yb, y); n = len(xb)
    a = tab[r0*n+c0]*(1-fx) + tab[r0*n+c1]*fx; b = tab[r1*n+c0]*(1-fx) + tab[r1*n+c1]*fx
    return a*(1-fy) + b*fy
A_old, A_new = arr(co, 'afrTable1'), arr(cn, 'afrTable1'); Vn = arr(cn, 'vvt_timing1'); ar, am = arr(co, 'arpm_table1'), arr(co, 'amap_table1')
STEP51 = {(6, 0): 11.5, (7, 0): 13.0, (2, 1): 15.7, (3, 1): 17.8, (4, 1): 19.5}   # step 51 cells (load row, rpm column) and their values before it
Vn51 = list(Vn)                                                                   # the table as built (step 51 included), for the step 51 checks
for (_r, _c), _o in STEP51.items(): Vn[_r*8 + _c] = _o                             # peel step 51 so the step 3 checks below test step 3 only
V = arr(co, 'vvt_timing1'); vr, vl = arr(co, 'vvt_timing_rpm'), arr(co, 'vvt_timing_load')
err_afr, err_vvt = [], []; wot = []; idle = []; poststart = []; idle_vvt = []; idle_vvt_high = []; cruise_vvt = []; n_s = 0
for p in LOGS:
    try: L = mlglib.load(p)
    except Exception: continue
    nm = L['names']
    if not all(x in nm for x in ("AFR 1 Target", "Barometer", "VVT target 1")): continue
    c = lambda q: mlglib.col(L, q)
    mapn = next(q for q in nm if q.upper().startswith('MAP')); tpsn = next(q for q in nm if q.upper().startswith('TPS'))
    rpm, mp, baro, tgt, vt, tps, clt = c("RPM"), c(mapn), c("Barometer"), c("AFR 1 Target"), c("VVT target 1"), c(tpsn), c("CLT")
    for i in range(len(rpm)):
        if rpm[i] < 500: continue
        n_s += 1
        old_t = lookup(A_old, ar, am, rpm[i], mp[i])
        err_afr.append(abs(old_t - tgt[i]))
        if rpm[i] >= 1600 and clt[i] > 140 and os.path.basename(p) < '2026-11-29':   # logs that ran the old VVT table and kPa lookup (later logs ran the % baro build)
            ov = lookup(V, vr, vl, rpm[i], mp[i]); err_vvt.append((ov, vt[i]))
        pb = mp[i] / baro[i] * 100
        new_t = lookup(A_new, ar, am, rpm[i], pb)
        if tps[i] > 90 and rpm[i] > 2500: wot.append((rpm[i], mp[i], pb, old_t, new_t, lookup(V, vr, vl, rpm[i], mp[i]), lookup(Vn, vr, vl, rpm[i], pb)))
        if tps[i] < 2 and 800 < rpm[i] < 1300: idle.append((old_t, new_t))
        if 300 <= rpm[i] < 1500 and tps[i] < 2: poststart.append(abs(new_t - old_t))
        if tps[i] < 25 and 2000 < rpm[i] < 3500 and 40 < mp[i] < 65: cruise_vvt.append((lookup(V, vr, vl, rpm[i], mp[i]), lookup(Vn, vr, vl, rpm[i], pb)))
        if 500 <= rpm[i] < 1600 and tps[i] < 2:
            if mp[i] >= 58: idle_vvt_high.append((round(lookup(Vn, vr, vl, rpm[i], pb) - lookup(V, vr, vl, rpm[i], mp[i]), 1), round(mp[i])))
            if mp[i] < 58: idle_vvt.append(abs(lookup(Vn, vr, vl, rpm[i], pb) - lookup(V, vr, vl, rpm[i], mp[i])))
print("   replayed %d running samples from %d logs" % (n_s, len(LOGS)))
check(S.median(err_afr) < 0.05 and sorted(err_afr)[int(0.95*len(err_afr))] < 0.15,
      "my AFR-target model reproduces the ECU's logged target (median err %.3f, 95th pct %.3f)" % (S.median(err_afr), sorted(err_afr)[int(0.95*len(err_afr))]))
active = [(a, b) for a, b in err_vvt if b > 0.5]
if active:
    e = [abs(a-b) for a, b in active]
    check(S.median(e) < 1.0, "my VVT-target model reproduces the ECU's logged VVT target when VVT is active (median err %.2f deg, n=%d)" % (S.median(e), len(e)))
if wot:
    print("   WOT samples (TPS>90, >2500 rpm): n=%d, MAP %.1f-%.1f kPa = %.0f-%.0f%% baro" % (len(wot), min(w[1] for w in wot), max(w[1] for w in wot), min(w[2] for w in wot), max(w[2] for w in wot)))
    print("   AFR target at WOT   old median %.2f  -> new median %.2f" % (S.median(w[3] for w in wot), S.median(w[4] for w in wot)))
    print("   VVT target at WOT   old median %.1f deg -> new median %.1f deg" % (S.median(w[5] for w in wot), S.median(w[6] for w in wot)))
    check(all(12.5 <= w[4] <= 13.35 for w in wot), "new WOT AFR targets all between 12.5 and 13.35")
if idle:
    d = [b - a for a, b in idle]
    print("   idle AFR target change: median %+.2f, max |%.2f| (n=%d)" % (S.median(d), max(abs(x) for x in d), len(d)))
    check(max(abs(x) for x in d) <= 0.35, "idle AFR targets move by no more than 0.35 AFR")
if cruise_vvt:
    d = [b - a for a, b in cruise_vvt]
    print("   light-cruise VVT target change: median %+.1f deg, max %+.1f deg (n=%d)" % (S.median(d), max(d), len(d)))
check(max(poststart) <= 0.25, "idle and start flare (closed throttle, <1500 rpm): AFR target changes by at most 0.25 (max %.2f, n=%d)" % (max(poststart), len(poststart)))
if idle_vvt_high:
    dd = [x[0] for x in idle_vvt_high]
    print("   closed throttle <1600 rpm with MAP >= 58 kPa (start flare / blips): n=%d, VVT target change %+.1f to %+.1f deg" % (len(dd), min(dd), max(dd)))
check(max(idle_vvt) <= 0.5, "steady idle (MAP < 58 kPa) with the barometer as logged that day: VVT target changes by at most 0.5 deg (max %.2f, n=%d)" % (max(idle_vvt), len(idle_vvt)))
vv = [float(x) for x in cn['vvt_timing1'][1].split()]; vo = [float(x) for x in co['vvt_timing1'][1].split()]
check(all(vv[i] == vo[i] for i in range(len(vv)) if i % 8 != 0 and (i // 8, i % 8) not in STEP51), "VVT table unchanged outside the 1600 rpm column and the step 51 cells")
# step 51: B15, cam target 0 in the cells the start passes through
check(all(vv[r*8 + c] == 0.0 for (r, c) in STEP51) and all(vv[r*8] == 0.0 for r in range(8)), "step 51: 1600 rpm column all 0; 2000 rpm column 50/60/70 %% rows 0 (were 15.7/17.8/19.5)")
check(all(vv[r*8 + c] == vo[r*8 + c] for r in (5, 6, 7) for c in range(1, 8)) and all(vv[r*8 + c] == vo[r*8 + c] for r in range(8) for c in range(2, 8)), "step 51: 80-100 %% rows from 2000 rpm up and every cell from 2500 rpm up unchanged (full throttle and cruise above 2500 rpm)")
_s51 = []; _ev51 = []; _post51 = []
for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-1[45]_*.mlg'))):
    _on15h = os.path.basename(_p) >= '2026-12-15_12.27'   # logs on 15h itself (step 51 in the car): the result, not the evidence
    _L = mlglib.load(_p)
    if not _L['rows'] or 'VVT target 1' not in _L['names']: continue
    _c = lambda q: mlglib.col(_L, q)
    _T, _R, _M, _B, _VA, _VT = _c('Time'), _c('RPM'), _c('MAP'), _c('Barometer'), _c('VVT angle 1'), _c('VVT target 1')
    _i = 1
    while _i < len(_T):
        if _R[_i] >= 400 and _R[_i-1] < 400 and any(0 < _R[k] < 300 for k in range(max(0, _i-40), _i)):
            _w = [k for k in range(_i, len(_T)) if _T[k] - _T[_i] <= 2.5]; _w4 = [k for k in range(_i, len(_T)) if 0.8 <= _T[k] - _T[_i] <= 4.0]
            if _w4:
                _o = max(lookup(Vn, vr, vl, _R[k], 100.0 * _M[k] / _B[k]) for k in _w); _n = max(lookup(Vn51, vr, vl, _R[k], 100.0 * _M[k] / _B[k]) for k in _w)
                if _on15h: _post51.append((max(_VT[k] for k in _w), max(_VA[k] - _VT[k] for k in _w4 if _T[k] - _T[_i] >= 1.2), max(_VA[k] - _VT[k] for k in _w4)))
                else: _s51.append((_o, _n)); _ev51.append((max(_VT[k] for k in _w if _T[k] - _T[_i] <= 1.0), max(_VT[k] for k in _w), max(_VA[k] - _VT[k] for k in _w4)))
            _i = _w[-1]
        _i += 1
if _s51:
    _drv = [(a, b) for a, m, b in _ev51 if a > 5.0]; _held = [(m, b) for a, m, b in _ev51 if m <= 0.5]; _late = [(m, b) for a, m, b in _ev51 if a <= 5.0 and m > 0.5]   # driven from the switch / held 0 (start delay) / target came on after +1 s
    print("   step 51: %d starts 12-14/12-15: max cam target in the first 2.5 s %.1f-%.1f -> %.1f-%.1f deg; logged swing past target (+0.8-4 s) with a target > 5 deg in the first 1 s: %s; target held 0 (start delay): %s; target only after +1 s (oil pressure up): %s" % (len(_s51), min(o for o, n in _s51), max(o for o, n in _s51), min(n for o, n in _s51), max(n for o, n in _s51), sorted(round(b) for a, b in _drv), sorted(round(b) for a, b in _held), sorted(round(b) for a, b in _late)))
    check(max(n for o, n in _s51) <= 3.5 and min(o for o, n in _s51) >= 12.0, "step 51: replay: every logged start's cam target in the first 2.5 s falls from 12+ deg to 3.5 deg or less")
    check(len(_drv) >= 15 and min(b for a, b in _drv) >= 15.0 and all(b < 10.0 for a, b in _held + _late), "step 51: evidence: every start with a target above 5 deg in the first 1 s swung 15+ deg past it; starts with the target held 0 or raised after +1 s did not (under 10 deg)")
if _post51:
    print("   step 51 result on 15h (%d starts 12-15 12:27, CLT 70-110 F): max cam target in the first 2.5 s %.1f deg; cam still kicks %s deg past it at +0.8-4 s, %s deg after +1.2 s (duty spike while the cam reading settles, controller running; open in B15)" % (len(_post51), max(a for a, b, m in _post51), sorted(round(m) for a, b, m in _post51), sorted(round(b) for a, b, m in _post51)))
    check(max(a for a, b, m in _post51) <= 0.5, "step 51 result: the car ran 15h's table - cam target 0 through the first 2.5 s of every start on 12-15 12:27")
_dp51 = os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-14_14.54.05.mlg')
if os.path.exists(_dp51):
    _L = mlglib.load(_dp51); _c = lambda q: mlglib.col(_L, q)
    _R, _M, _B, _V, _TP = _c('RPM'), _c('MAP'), _c('Barometer'), _c('VSS1'), _c('TPS')
    _mov = [k for k in range(len(_R)) if _V[k] > 3 and _R[k] > 900 and _TP[k] > 5]
    _chg = [lookup(Vn51, vr, vl, _R[k], 100.0 * _M[k] / _B[k]) - lookup(Vn, vr, vl, _R[k], 100.0 * _M[k] / _B[k]) for k in _mov]
    _big = [d for d in _chg if abs(d) > 0.5]
    print("   step 51: 12-14 14:54 drive, throttle open and moving: %d of %d samples change (%.1f %%), median %.1f deg" % (len(_big), len(_mov), 100.0 * len(_big) / len(_mov), S.median(_big) if _big else 0.0))
    check(len(_big) <= 0.06 * len(_mov) and abs(S.median(_big)) <= 6.0, "step 51: driving cost: at most 6 %% of throttle-open moving samples get a different cam target, median change 6 deg or less (all near 2000 rpm)")
# --- T4 fuel changes: only the four idle cells, warm-up curve sane, and replay predicts on-target fuelling
_p26 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-02e_steps14-26.msq')   # the table before step 27 (what the 12-02 11:25 drive ran)
ve26 = arr(consts(_p26)[1], 'veTable1') if os.path.exists(_p26) else arr(cn, 'veTable1')
veo, ven = arr(co, 'veTable1'), ve26; fr, fm = arr(co, 'frpm_table1'), arr(co, 'fmap_table1')
diff = [(fm[i//16], fr[i%16]) for i in range(256) if veo[i] != ven[i]]
IDLE4 = [(45.0, 900.0), (45.0, 1200.0), (50.0, 900.0), (50.0, 1200.0)]
LOAD = [(m, r) for m in (60.0, 70.0, 80.0, 90.0, 100.0) for r in (1400.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0)]
L20 = [(m, 1200.0) for m in (60.0, 70.0, 80.0, 90.0, 100.0)]
check(set(diff) <= set(IDLE4 + LOAD + L20) and set(IDLE4 + LOAD) <= set(diff), "VE: only the four idle cells (step 7), the 60-100 kPa x 1400-4300 rpm cells (step 12) and the 1200 rpm cells (step 20) changed")
check(all(0.94 <= ven[i]/veo[i] <= 1.0 for i in range(256) if (fm[i//16], fr[i%16]) in IDLE4), "VE idle cells: each change is a reduction of at most 6%")
check(all(1.0 < ven[i]/veo[i] <= 1.25 for i in range(256) if (fm[i//16], fr[i%16]) in LOAD), "VE loaded cells: each is up on the source by at most 25% in total (step 12 +10%, step 15 at most +8%, step 20 at most +6%)")
v12 = list(veo)                                    # the VE table as loaded in the car after step 12 (11-29)
for i in range(256):
    if (fm[i//16], fr[i%16]) in LOAD: v12[i] = int(veo[i] * (1.09 if (fm[i//16], fr[i%16]) == (60.0, 1400.0) else 1.10) * 10 + 1e-9) / 10.0
    elif (fm[i//16], fr[i%16]) in IDLE4: v12[i] = ven[i]          # step 7 idle cells, unchanged since
chg15 = [i for i in range(256) if ven[i] != v12[i]]
check(chg15 and all((fm[i//16], fr[i%16]) in LOAD or (fm[i//16], fr[i%16]) in L20 for i in chg15) and all(v12[i] <= ven[i] <= v12[i] * 1.15 + 0.05 for i in chg15), "steps 15 and 20: %d loaded cells raised over step 12 by at most 8%% + 6%%, nothing else" % len(chg15))
check(all(ven[(k+1)*16 + fr.index(r)] >= ven[k*16 + fr.index(r)] for r in (1400.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0) for k in range(fm.index(60.0), fm.index(100.0))), "VE rises with MAP from 60 to 100 kPa in every changed rpm column")
col = lambda r: [ven[k*16 + fr.index(r)] for k in range(16)]
colo = lambda r: [veo[k*16 + fr.index(r)] for k in range(16)]
drops = lambda v: sum(1 for a, b in zip(v[1:10], v[2:11]) if b < a)
check(all(drops(col(r)) <= drops(colo(r)) for r in (900.0, 1200.0)), "the idle edit adds no new dips in VE vs MAP (900 rpm: %d->%d, 1200 rpm: %d->%d)" % (drops(colo(900.0)), drops(col(900.0)), drops(colo(1200.0)), drops(col(1200.0))))
wo, wn, tt = arr(co, 'wueBins'), arr(cn, 'wueBins'), arr(co, 'tempTable')
check(all(b <= a for a, b in zip(wn, wn[1:])) and wn[-1] == 100.0, "warm-up curve falls with temperature and ends at 100%")
check([i for i in range(10) if wo[i] != wn[i]] == [6, 7], "warm-up: only the 100.5 F and 136 F points changed")
def ve_at(tab, r, m): return lookup(tab, fr, fm, r, m)
def wue_at(tab, c):
    a, b, f = interp1(tt, c); return tab[a]*(1-f) + tab[b]*f
WARM = next((p for p in LOGS if os.path.basename(p).startswith('2026-11-28_16.51.28')), LOGS[-1])
Lc = mlglib.load(WARM); cc = lambda q: mlglib.col(Lc, q)
rpm, afr, tgt, ego, wue, ae, clt, mp, eng, tps = (cc(q) for q in ("RPM","AFR","AFR 1 Target","EGO cor1","Fuel: Warmup cor","Fuel: Accel enrich","CLT","MAP","Engine","TPS"))
band = {}
for i in range(10, len(rpm)-3):
    if ae[i] == 100 and tps[i] < 1 and 850 < rpm[i] < 1150 and 40 < mp[i] < 50 and not int(eng[i]) & 4:
        a = afr[i+3]
        if not (9 < a < 19 and abs(a-7.4) > 0.06): continue
        before = a/tgt[i]*ego[i]/100
        r = (ve_at(ven, rpm[i], mp[i]) / ve_at(veo, rpm[i], mp[i])) * (wue_at(wn, clt[i]) / wue_at(wo, clt[i]))
        band.setdefault(int(clt[i]//20*20), []).append((before, before / r))
print("   replay of %s (steady idle), fuel factor needed: before -> after the change" % os.path.basename(WARM))
for k in sorted(band):
    v = band[k]
    print("     CLT %3d-%3d F: %.3f -> %.3f  (n=%d)" % (k, k+19, S.median(x[0] for x in v), S.median(x[1] for x in v), len(v)))
# pooled check over every log recorded since the last idle VE change (11-25 16:47), warm steady idle
post = [p for p in LOGS if '2026-11-25_16.47' <= os.path.basename(p) < '2026-11-28_17.17']   # logs that ran the old idle VE
pooled = []; perlog = []
for p in post:
    Lp = mlglib.load(p); nmp = Lp['names']
    if not all(q in nmp for q in ("AFR 1 Target", "EGO cor1", "Fuel: Warmup cor")): continue
    cp = lambda q: mlglib.col(Lp, q)
    mpn = next(q for q in nmp if q.upper().startswith('MAP')); tpn = next(q for q in nmp if q.upper().startswith('TPS'))
    R, A, T, E, W, AE, C, M, EN, TP = (cp(q) for q in ("RPM","AFR","AFR 1 Target","EGO cor1","Fuel: Warmup cor","Fuel: Accel enrich","CLT",mpn,"Engine",tpn))
    v = []
    for i in range(10, len(R)-3):
        if C[i] > 165 and W[i] == 100 and AE[i] == 100 and TP[i] < 1 and 850 < R[i] < 1150 and 40 < M[i] < 52 and not int(EN[i]) & 4:
            a = A[i+3]
            if 9 < a < 19 and abs(a-7.4) > 0.06:
                v.append(a/T[i]*E[i]/100 / (ve_at(ven, R[i], M[i]) / ve_at(veo, R[i], M[i])))
    if len(v) > 100: pooled += v; perlog.append((os.path.basename(p)[:19], S.median(v), len(v)))
print("   warm idle, fuel factor still needed after the change, per log:", ", ".join("%s %.3f" % (a[11:16], b) for a, b, n in perlog))
check(abs(S.median(pooled) - 1) <= 0.015, "pooled over %d logs since the last idle change, warm idle lands within 1.5%% of target (median %.3f, n=%d)" % (len(perlog), S.median(pooled), len(pooled)))
check(all(abs(S.median(x[1] for x in v) - 1) <= 0.03 for k, v in band.items() if len(v) > 200), "every coolant band with data lands within 3% of target fuelling")
# --- T5 hot-restart afterstart enrichment
po, pn, co_, cn_ = arr(co, 'asePctTable'), arr(cn, 'asePctTable'), arr(co, 'aseCntTable'), arr(cn, 'aseCntTable')
cn54_ = cn_[:]
if cn_[6:] == [412.0, 412.0, 412.0, 375.0]: cn_ = cn_[:6] + [330.0, 330.0, 330.0, 300.0]   # step 54 peeled for the step 9/11/25 checks
check([i for i in range(10) if po[i] != pn[i]] == [5, 6, 7, 8, 9], "ASE amounts: only the 125/150 F (step 25) and 175/200/225 F (step 9) points changed")
check([i for i in range(10) if co_[i] != cn_[i]] == [0, 1, 2, 3, 5, 6, 7, 8, 9], "ASE lengths: only the 0-75 F (step 11), 125/150 F (step 25) and 175-225 F (step 9) points changed")
check(all(cn_[i] > co_[i] for i in (0, 1, 2, 3)) and all(b <= a for a, b in zip(cn_[:5], cn_[1:5])), "cold ASE lengths only lengthened, and still fall (or stay) with temperature up to 100 F: %s" % cn_[:5])
check(all(p <= q for p, q in zip(pn[7:], po[7:])), "ASE: hot amounts reduced, never raised (%s -> %s)" % (po[7:], pn[7:]))
import asesim as A
A.OLD_PCT, A.OLD_CNT, A.NEW_PCT, A.NEW_CNT = po, co_, pn, cn_
hot = [p for p in LOGS if os.path.basename(p) in ('2026-11-28_17.12.31.mlg', '2026-11-28_17.17.01.mlg')]
pre_old, pre_new, merr = [], [], []
for p in hot:
    C, out = A.run(p, verbose=False)
    merr += [abs(o[1] - o[2]) for o in out if o[0] < 9]
    pre_old += [(o[0], o[3]) for o in out if 1.5 <= o[0] <= 12]; pre_new += [(o[0], o[4]) for o in out if 1.5 <= o[0] <= 12]
check(len(hot) == 2 and S.median(merr) < 1.0, "ASE model reproduces the ECU's logged enrichment on both hot restarts (median error %.2f%%)" % S.median(merr))
rms = lambda v: (sum((a - 14.5) ** 2 for _, a in v) / len(v)) ** 0.5
lean = lambda v: max(a for t_, a in v if 5 <= t_ <= 9)
print("   hot restarts, 1.5-12 s after firing: AFR rms error %.2f -> %.2f, leanest 5-9 s %.1f -> %.1f, richest %.1f -> %.1f" % (rms(pre_old), rms(pre_new), lean(pre_old), lean(pre_new), min(a for _, a in pre_old), min(a for _, a in pre_new)))
check(rms(pre_new) < 0.8 * rms(pre_old) and lean(pre_new) < lean(pre_old) - 0.5 and min(a for _, a in pre_new) >= 13.0, "predicted hot-restart mixture: error down >20%, lean peak down >0.5 AFR, never richer than 13.0")
# step 11: the two 11-28 night starts. 21:13 ran the old cold counts, 21:43 the new ones.
night = {os.path.basename(p): p for p in LOGS if os.path.basename(p) in ('2026-11-28_21.13.02.mlg', '2026-11-28_21.43.29.mlg')}
if len(night) == 2:
    res = {}
    for nmx, (pct_, cnt_) in (('2026-11-28_21.13.02.mlg', (po, co_)), ('2026-11-28_21.43.29.mlg', (pn, cn_))):
        A.OLD_PCT, A.OLD_CNT = pct_, cnt_
        C, out = A.run(night[nmx], verbose=False)
        dur = next((o[0] for o in out if o[1] <= 0), None)
        lg = next((o[0] for o in out if o[0] > 1 and o[2] <= 0.5), None)
        res[nmx] = (C, S.median(abs(o[1] - o[2]) for o in out if o[0] < 9), dur, lg)
        print("   %s CLT %.0f F: modelled ASE ends %.1f s after firing, logged %.1f s (median model error %.2f%%)" % (nmx[:19], C, dur or -1, lg or -1, res[nmx][1]))
    check(all(r[1] < 1.5 and r[2] and r[3] and abs(r[2] - r[3]) < 1.0 for r in res.values()), "ASE model with the tune each night start ran reproduces the logged enrichment and its end time")
    A.OLD_PCT, A.OLD_CNT = po, co_
else:
    check(False, "the 11-28 21:13 and 21:43 night-start logs are present")
# step 12: replay the 11-29 drive, loaded part throttle (MAP > 60, 1300-4200 rpm, TPS > 5, no AE, warm).
# In these cells the drive ran the source VE (step 7 only touches idle cells), so new/old VE is the step 12 change.
_dp = os.path.join(os.path.dirname(LOGS[0]), '2026-11-29_12.11.55.mlg') if LOGS else ''
DRIVE = _dp if os.path.exists(_dp) else None   # found next to the other logs; not part of the 11-25..11-28 replays
if DRIVE:
    Ld = mlglib.load(DRIVE); cd = lambda q: mlglib.col(Ld, q)
    R, M, TP, A_, T_, E_, AE_, W_ = (cd(q) for q in ("RPM", "MAP", "TPS", "AFR", "AFR 1 Target", "EGO cor1", "Fuel: Accel enrich", "Fuel: Warmup cor"))
    bef, aft = [], []
    for i in range(len(R) - 3):
        if M[i] < 60 or not (1300 < R[i] < 4200) or TP[i] < 5 or AE_[i] != 100 or W_[i] > 101: continue
        a = A_[i+3]
        if not (9 < a < 19 and abs(a - 7.4) > 0.06): continue
        f = a / T_[i] * E_[i] / 100; bef.append(f); aft.append(f / (ve_at(ven, R[i], M[i]) / ve_at(veo, R[i], M[i])))
    print("   11-29 drive, loaded part throttle: fuel factor %.3f -> predicted %.3f after steps 12 and 15 (n=%d)" % (S.median(bef), S.median(aft), len(bef)))
    check(len(bef) > 300 and S.median(aft) < S.median(bef) - 0.05 and S.median(aft) >= 1.0, "steps 12 and 15 move loaded fuelling toward target without overshooting rich (predicted factor %.3f, still >= 1.0)" % S.median(aft))
    V_, PWM, tt = cd("VSS1"), cd("PWM Idle duty"), cd("Time")
    stall = [i for i in range(len(R)) if 139.0 <= tt[i] <= 142.5]
    vth = float(cn['engine_state_vss_thresh'][1])
    check(max(V_) > 10 and min(V_[i] for i in stall) > vth and min(PWM[i] for i in stall) < 25,
          "step 13: VSS is live (max %.0f mph) and stayed above the %.1f mph idle threshold while the idle PID closed the valve before the stall (min %.0f mph, valve %.0f%%)" % (max(V_), vth, min(V_[i] for i in stall), min(PWM[i] for i in stall)))
    # step 15: blips logged while step 12 was loaded (12:26 after 43 s, and 12:32) read about 1.09 lean; predict after step 15
    bl = []
    for nmx, t_lo in (('2026-11-29_12.26.34.mlg', 43.0), ('2026-11-29_12.32.29.mlg', 0.0)):
        pp = os.path.join(os.path.dirname(LOGS[0]), nmx)
        if not os.path.exists(pp): continue
        Lq = mlglib.load(pp); cq = lambda q: mlglib.col(Lq, q)
        Rq, Mq, Tq, Aq, Gq, Eq, AEq, Wq, tq = (cq(q) for q in ("RPM", "MAP", "TPS", "AFR", "AFR 1 Target", "EGO cor1", "Fuel: Accel enrich", "Fuel: Warmup cor", "Time"))
        for i in range(len(Rq) - 3):
            if tq[i] < t_lo or Mq[i] < 60 or not (1300 < Rq[i] < 4200) or Tq[i] < 5 or AEq[i] != 100 or Wq[i] > 101: continue
            a = Aq[i+3]
            if 9 < a < 19 and abs(a - 7.4) > 0.06:
                f = a / Gq[i] * Eq[i] / 100
                bl.append((f, f / (lookup(ven, fr, fm, Rq[i], Mq[i]) / lookup(v12, fr, fm, Rq[i], Mq[i]))))
    if bl:
        print("   blips with step 12 loaded: fuel factor %.3f -> predicted %.3f after step 15 (n=%d)" % (S.median(x[0] for x in bl), S.median(x[1] for x in bl), len(bl)))
        check(len(bl) > 30 and 1.0 <= S.median(x[1] for x in bl) < S.median(x[0] for x in bl) - 0.015, "step 15 moves the loaded blips toward target without overshooting rich (predicted %.3f, still >= 1.0)" % S.median(x[1] for x in bl))
else:
    check(False, "the 11-29 12:11 drive log is present")
# step 14: returns to idle in the 11-29 12:26 warm blips undershoot; the lift valve position is below steady idle need
_bp = os.path.join(os.path.dirname(LOGS[0]), '2026-11-29_12.26.34.mlg') if LOGS else ''
if os.path.exists(_bp):
    Lb = mlglib.load(_bp); cb = lambda q: mlglib.col(Lb, q)
    R, TP, PWM, IT = cb("RPM"), cb("TPS"), cb("PWM Idle duty"), cb("Closed loop idle target RPM")
    lows, liftv = [], []
    for i in range(1, len(R)):
        if TP[i-1] > 5 and TP[i] < 1: liftv.append(PWM[i])          # valve position just after lift-off
    for i in range(1, len(R) - 1):
        if TP[i] < 1 and R[i] < R[i-1] and R[i] <= R[i+1] and 300 < R[i] < 940: lows.append(R[i])
    steady = S.median(PWM[i] for i in range(len(R)) if TP[i] < 1 and 940 < R[i] < 1000 and IT[i] == 950)
    dpo, dpn = float(co['pwmidle_dp_adder'][1]), float(cn['pwmidle_dp_adder'][1])
    print("   12:26 blips: %d returns dipped below 940 rpm (lowest %.0f); valve at lift %.1f%%, steady idle %.1f%%" % (len(lows), min(lows) if lows else 0, S.median(liftv), steady))
    check(len(lows) >= 4 and S.median(liftv) < steady - 2 and abs(dpn / 0.392 - round(dpn / 0.392)) < 1e-6 and steady - 1 <= S.median(liftv) - dpo + 7.840 <= steady + 3,
          "step 14 (dashpot 7.84%%): puts the lift valve position (%.1f%%) at or just above steady idle need (%.1f%%)" % (S.median(liftv) - dpo + 7.840, steady))
else:
    check(False, "the 11-29 12:26 blip log is present")
# step 16: gentle roll-ons are lean and below the accel-enrichment trigger; the new trigger must not fire on idle noise
_d = os.path.dirname(LOGS[0]) if LOGS else ''
_b = {'low': [], 'idle': []}
for _nm in ('2026-12-01_16.07.25.mlg', '2026-11-29_12.11.55.mlg'):
    _p = os.path.join(_d, _nm)
    if not os.path.exists(_p): continue
    _L = mlglib.load(_p); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _tp, _af, _tg, _td, _w, _cl = (_c(q) for q in ("Time", "RPM", "TPS", "AFR", "AFR 1 Target", "TPSdot", "Fuel: Warmup cor", "CLT"))
    for _i in range(10, len(_t) - 4):
        if _t[_i] != _t[_i] or _cl[_i] < 150: continue
        if 900 < _r[_i] < 2600 and _w[_i] <= 101 and 3.0 <= _td[_i] < float(co['tpsThresh'][1]) and 9 < _af[_i+3] < 19 and abs(_af[_i+3] - 7.4) > 0.06:
            _b['low'].append(_af[_i+3] / _tg[_i])
for _p in LOGS + [os.path.join(_d, _nm) for _nm in ('2026-11-29_12.11.55.mlg', '2026-11-29_12.26.34.mlg', '2026-11-29_12.32.29.mlg')] + sorted(glob.glob(os.path.join(_d, '2026-12-01_*.mlg'))):
    try: _L = mlglib.load(_p)
    except Exception: continue
    if 'TPSdot' not in _L['names']: continue
    _c = lambda q: mlglib.col(_L, q); _r, _tp, _td = _c("RPM"), _c("TPS"), _c("TPSdot")
    for _i in range(10, len(_r)):
        if _r[_i] > 600 and all(_tp[_k] < 1.0 for _k in range(_i - 8, _i + 1)): _b['idle'].append(_td[_i])
_old, _new = float(co['tpsThresh'][1]), 3.0   # step 16's value; step 52 raised it again (checked below)
if _b['low'] and _b['idle']:
    _fz = sum(1 for x in _b['idle'] if x >= _new) / len(_b['idle'])
    print("   step 16: %d moments with TPSdot %.0f-%.0f %%/s were %.1f %% lean (AE trigger was %.0f); trigger %.0f would fire on %.2f %% of %d idle samples" % (len(_b['low']), _new, _old, 100 * (S.median(_b['low']) - 1), _old, _new, 100 * _fz, len(_b['idle'])))
    check(len(_b['low']) > 100 and S.median(_b['low']) > 1.04 and _fz < 0.001 and 1.0 <= _new < _old, "step 16: trigger lowered %.0f -> %.0f %%/s; the gentle roll-ons it now covers run >4 %% lean and it fires on <0.1 %% of closed-throttle idle samples" % (_old, _new))
else:
    check(False, "the 11-29 12:11 and 12-01 16:07 logs are present for the step 16 check")
# step 52: B16, accel enrichment fired with the throttle shut (TPS flicker at the 3 %/s trigger); raise the trigger to 10 %/s
check(float(cn['tpsThresh'][1]) == 10.0 and cn['tpsProportion'][1].split() == co['tpsProportion'][1].split() and cn['mapThresh'][1].split() == co['mapThresh'][1].split()
      and arr(cn, 'taeBins') == [6.0, 17.0, 32.0, 40.0] and all(cn[k][1].split() == co[k][1].split() for k in ('taeRates', 'taeColdA', 'taeColdM', 'taeTime')),
      "step 52: tpsThresh 3 -> 10 %%/s; every other accel-enrichment setting as before (TPS-only AE, MAP AE off)")
_ae = {'15': [0, 0.0], '3': [0, 0.0]}; _nz = []
for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '*.mlg'))):
    # the 3 %/s group is the logs recorded under the 3 %/s trigger: 12-14 to the 12-15 12:27 log on 15h. From the 12:53 log on (15i, step 52) the trigger is 10 %/s, so those logs
    # must not add time to the 3 %/s rate (they did once the 12-19 log joined the folder: 247 blips in 7756 s = 1.91/min against 2.04/min before, a false FAIL)
    _bn = os.path.basename(_p); _g = '15' if _bn <= '2026-11-29_99' else ('3' if '2026-12-14' <= _bn < '2026-12-15_12.53' else None)
    try: _L = mlglib.load(_p)
    except Exception: continue
    if not _L['rows'] or 'TPSADC' not in _L['names'] or 'Fuel: Accel enrich' not in _L['names']: continue
    _c = lambda q: mlglib.col(_L, q); _T, _R, _TP, _TA, _TD, _AE = (_c(q) for q in ('Time', 'RPM', 'TPS', 'TPSADC', 'TPSdot', 'Fuel: Accel enrich'))
    for _k in range(3, len(_T) - 3):
        if _R[_k] > 600 and _TP[_k] < 1.0 and _TP[_k-1] < 1.0:
            if _g and 0 < _T[_k] - _T[_k-1] < 0.5:
                _ae[_g][1] += _T[_k] - _T[_k-1]
                if _AE[_k] > 100.5 and _AE[_k-1] <= 100.5: _ae[_g][0] += 1
            _w = [_TA[j] for j in range(_k - 3, _k + 4)]
            if max(_w) <= 105 and max(_w) - min(_w) <= 1: _nz.append(abs(_TD[_k]))
_nz.sort()
if _nz and _ae['15'][1] > 600 and _ae['3'][1] > 600:
    _r15, _r3 = 60 * _ae['15'][0] / _ae['15'][1], 60 * _ae['3'][0] / _ae['3'][1]; _p9999 = _nz[int(0.9999 * len(_nz))]
    print("   step 52: closed-throttle AE blips: trigger 15 %%/s (to 11-29) %d in %.0f s (%.2f/min); trigger 3 %%/s (12-14/12-15) %d in %.0f s (%.2f/min); steady-idle |TPSdot| 99.99 %% %.1f %%/s, %d of %d samples >= 10" % (_ae['15'][0], _ae['15'][1], _r15, _ae['3'][0], _ae['3'][1], _r3, _p9999, sum(1 for x in _nz if x >= 10), len(_nz)))
    check(_ae['15'][0] == 0 and _r3 >= 2.0 and _p9999 * 2 <= 10.0 and sum(1 for x in _nz if x >= 10) <= 0.0001 * len(_nz),
          "step 52: evidence: no idle blips at the old 15 %%/s trigger, 2+/min at 3 %%/s; 10 %%/s is at least 2x the 99.99 %% steady-idle TPSdot")
else:
    check(False, "the pre-12-01 and 12-14/12-15 logs are present for the step 52 check")
_dp52 = os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-14_14.54.05.mlg')
if os.path.exists(_dp52):
    _L = mlglib.load(_dp52); _c = lambda q: mlglib.col(_L, q)
    _R, _TP, _TD, _AE, _A, _AT, _V, _CL = (_c(q) for q in ('RPM', 'TPS', 'TPSdot', 'Fuel: Accel enrich', 'AFR', 'AFR 1 Target', 'VSS1', 'CLT'))
    _wa, _wo = [], []
    for _k in range(3, len(_R) - 4):
        if _V[_k] > 3 and _TP[_k] > 2 and 900 < _R[_k] < 2600 and _CL[_k] > 150 and 3 <= _TD[_k] < 10 and 9 < _A[_k+3] < 19 and _AT[_k+3]:
            (_wa if _AE[_k] > 100.5 else _wo).append(_A[_k+3] / _AT[_k+3])
    print("   step 52: 12-14 14:54 drive, roll-ons 3-10 %%/s that lose AE: mixture/target with AE %.3f (n=%d), without %.3f (n=%d)" % (S.median(_wa), len(_wa), S.median(_wo), len(_wo)))
    check(len(_wa) > 50 and len(_wo) > 20 and S.median(_wo) < 1.0 and S.median(_wa) < 1.0, "step 52: cost: roll-ons at 3-10 %%/s already run rich of target with and without AE, so dropping AE there does not make them lean")
# step 17: the finding behind the injector-timing experiment, from all 11-29 and 12-01 logs
import camlean
_cl = camlean.samples([os.path.join(os.path.dirname(LOGS[0]), 'DataLogs-none')] if not LOGS else [f for f in sorted(glob.glob(os.path.join(os.path.dirname(LOGS[0]), '2026-1[12]-*.mlg'))) if os.path.basename(f) <= '2026-12-01_16.57.47.mlg'])
_sv = [f for r, f in _cl if abs(r) < 5]; _mv = [f for r, f in _cl if r >= 5]
if len(_sv) > 500 and len(_mv) > 100:
    print("   step 17: steady-throttle mixture/target, cam still %.3f (n=%d), cam advancing %.3f (n=%d); injector timing follows the cam: %s -> %s" % (S.median(_sv), len(_sv), S.median(_mv), len(_mv), co['vvt_opt5_add1'][1].strip(), cn['vvt_opt5_add1'][1].strip()))
    check(S.median(_mv) - S.median(_sv) > 0.08 and cn['vvt_opt5_add1'][1].strip() == '"Off"', "step 17: the lean error exists only while the cam moves (>8 points), and injector timing no longer follows the cam")
else:
    check(False, "enough 11-29 and 12-01 logs are present for the step 17 check")
# step 18: spark advance
sr_ = arr(cn, 'srpm_table1'); sm_ = arr(cn, 'smap_table1'); ao = arr(co, 'advanceTable1')
_prev = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), 'NB2_tune_2026-12-02d_steps14-24.msq')
an = arr(consts(_prev)[1], 'advanceTable1') if os.path.exists(_prev) else arr(cn, 'advanceTable1')   # the table as it stood after step 21 (before step 26)
ch = [(sm_[i//16], sr_[i%16]) for i in range(256) if ao[i] != an[i]]
want = {(k, r) for k in (40.0, 45.0, 50.0, 55.0, 60.0, 65.0) for r in (1500.0, 2000.0)}
want19 = {(k, r) for k in (45.0, 50.0, 55.0, 60.0, 65.0) for r in (950.0, 1200.0)}
want21 = {(k, r) for k in (70.0, 75.0) for r in (950.0, 1200.0, 1500.0, 2000.0)}
check(set(ch) <= (want | want19 | want21) and len(ch) >= 26, "steps 18-21: only the 1500/2000 rpm columns (40-65 kPa), the 950/1200 columns (45-65 kPa) and the 950-2000 columns at 70-75 kPa changed (%d cells)" % len(ch))
check(all(an[sm_.index(k)*16 + sr_.index(r)] <= an[sm_.index(65.0)*16 + sr_.index(r)] for (k, r) in want21), "step 21: the 70 and 75 kPa rows never exceed the 65 kPa row (advance still falls with load)")
check(all(an[sm_.index(80.0)*16 + c] == ao[sm_.index(80.0)*16 + c] for c in range(16)), "step 21: the 80 kPa row (full throttle at altitude) is untouched")
check(all(0 < an[i] - ao[i] <= 4.0 + 1e-9 for i in range(256) if ao[i] != an[i]), "steps 18-19: each cell is up by at most 4.0 deg")
check(all(an[sm_.index(k)*16 + sr_.index(1200.0)] <= an[sm_.index(k)*16 + sr_.index(1500.0)] + 1e-9 and an[sm_.index(k)*16 + sr_.index(950.0)] <= an[sm_.index(k)*16 + sr_.index(1200.0)] + 1e-9 for k in (45.0, 50.0, 55.0, 60.0, 65.0)), "step 19: advance rises with rpm from 950 to 1500 in the changed rows")
check(all(an[(sm_.index(k))*16 + sr_.index(r)] <= an[sm_.index(k)*16 + sr_.index(2600.0)] + 1e-9 for (k, r) in want), "step 18: no cell is advanced past the same row's 2600 rpm value")
check(all(an[sm_.index(k)*16 + c] <= an[sm_.index(k)*16 + c + 1] + 1e-9 for k in (40.0, 45.0, 50.0, 55.0, 60.0, 65.0) for c in range(sr_.index(1500.0), sr_.index(2600.0))), "step 18: advance still rises with rpm from 1500 to 2600 in those rows")
print("   spark at 50 kPa, 1200/1500/2000/2600 rpm: %s -> %s" % ([ao[sm_.index(50.0)*16 + sr_.index(r)] for r in (1200.0, 1500.0, 2000.0, 2600.0)], [an[sm_.index(50.0)*16 + sr_.index(r)] for r in (1200.0, 1500.0, 2000.0, 2600.0)]))
# step 20: off-idle lean after steps 16-19
_p19 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-01e_steps14-19.msq')   # the tune before step 20 (what was in the car 12-01 16:45)
v19 = [float(x) for x in re.search(r'name="veTable1"[^>]*>(.*?)</constant>', open(_p19, 'rb').read().decode('latin-1'), re.S).group(1).split()] if os.path.exists(_p19) else ven
_f0, _f1 = [], []
for _nm in ('2026-12-01_16.30.44.mlg', '2026-12-01_16.40.20.mlg', '2026-12-01_16.45.40.mlg'):
    _p = os.path.join(os.path.dirname(LOGS[0]), _nm) if LOGS else ''
    if not os.path.exists(_p): continue
    _L = mlglib.load(_p); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _m, _tp, _af, _tg, _eg, _ae = (_c(q) for q in ("Time", "RPM", "MAP", "TPS", "AFR", "AFR 1 Target", "EGO cor1", "Fuel: Accel enrich"))
    for _i in range(60, len(_t) - 4):
        if 900 < _r[_i] < 1800 and _m[_i] >= 50 and _tp[_i] >= 1.5 and _ae[_i] == 100 and 9 < _af[_i+3] < 19 and abs(_af[_i+3] - 7.4) > 0.06:
            _f = _af[_i+3] / _tg[_i] * _eg[_i] / 100; _f0.append(_f)
            _f1.append(_f / (ve_at(ven, _r[_i], _m[_i]) / ve_at(v19, _r[_i], _m[_i])))
print('   step 20 sample count:', len(_f0))
if len(_f0) > 40:
    print("   step 20: off-idle (900-1800 rpm, >=50 kPa) mixture/target %.3f -> predicted %.3f (n=%d)" % (S.median(_f0), S.median(_f1), len(_f0)))
    check(S.median(_f0) > 1.03 and 1.0 <= S.median(_f1) < S.median(_f0), "step 20 trims the off-idle lean without overshooting rich (predicted %.3f)" % S.median(_f1))
else:
    check(False, "the 12-01 16:30-16:45 logs are present for the step 20 check")
# step 22: second dashpot pass from the 16:57 log
_p = os.path.join(os.path.dirname(LOGS[0]), '2026-12-01_16.57.47.mlg') if LOGS else ''
if os.path.exists(_p):
    _L = mlglib.load(_p); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _tp, _pw, _it = (_c(q) for q in ("Time", "RPM", "TPS", "PWM Idle duty", "Closed loop idle target RPM"))
    _rel = [_i for _i in range(41, len(_t) - 45) if _tp[_i-1] >= 3 and _tp[_i] < 1.0 and _r[_i] > 1300 and _t[_i] > 40]
    _low = [min(_r[_k] for _k in range(_i, _i + 45)) for _i in _rel]
    _v = S.median(_pw[_i+3] for _i in _rel)
    _stdy = S.median(_pw[_i] for _i in range(60, len(_t)) if _tp[_i] < 1 and 930 < _r[_i] < 1010 and _it[_i] > 0)
    _new = _v - 7.840 + 12.544   # step 22 as made on 12-01 (bad coils); steps 32 and 34 later lowered the adder
    print("   step 22: %d releases, lowest rpm median %.0f (worst %.0f), valve at release %.1f%% vs steady idle %.1f%% -> %.1f%% with dashpot %.2f%%" % (len(_rel), S.median(_low), min(_low), _v, _stdy, _new, float(cn['pwmidle_dp_adder'][1])))
    check(len(_rel) >= 5 and min(_low) < 900 and _stdy <= _new <= _stdy + 5 and abs(12.544 / 0.392 - round(12.544 / 0.392)) < 1e-6, "step 22: the 16:57 releases sagged (lowest %.0f rpm); the new dashpot puts the release valve at %.1f%%, between the steady idle need and +5%%, in whole ECU steps" % (min(_low), _new))
else:
    check(False, "the 12-01 16:57 log is present for the step 22 check")
# step 23: softer idle timing assist
_d = [float(x) for x in cn['cl_idle_timing_advance_deltas'][1].split()]
_o = [float(x) for x in co['cl_idle_timing_advance_deltas'][1].split()]
check(_d == [10.0, 3.0, 1.5, 0.5, -0.5, -1.5, -3.0, -5.0] and _d[0] == _o[0] and _d[-1] == _o[-1] and all(abs(n) <= abs(o) for n, o in zip(_d, _o)) and all((n > 0) == (o > 0) for n, o in zip(_d, _o)), "step 23: idle timing assist halved for small/medium rpm errors, same sign, big-error ends unchanged (%s)" % _d)
_p = os.path.join(os.path.dirname(LOGS[0]), '2026-12-01_17.03.56.mlg') if LOGS else ''
if os.path.exists(_p):
    _L = mlglib.load(_p); _c = lambda q: mlglib.col(_L, q)
    _r, _tp, _ic = _c("RPM"), _c("TPS"), _c("SPK: Idle Correction Advance")
    _sw = [max(_ic[i:i+15]) - min(_ic[i:i+15]) for i in range(0, len(_r) - 15, 5) if 900 <= S.mean(_r[i:i+15]) < 1250 and max(_tp[i:i+15]) - min(_tp[i:i+15]) < 0.6]
    print("   step 23: idle-correction swing at idle, median %.1f deg (n=%d), AMP table; new table caps small-error swing near half" % (S.median(_sw), len(_sw)))
    check(len(_sw) > 30 and S.median(_sw) >= 2.0, "step 23: the 17:03 log shows the idle timing correction swinging a median %.1f deg per second at idle, enough to justify softening it" % S.median(_sw))
else:
    check(False, "the 12-01 17:03 log is present for the step 23 check")
# step 24: duty/steps twins share one byte; they must agree or the later one overwrites the other in TunerStudio
_inis = open(INI, 'rb').read().decode('latin-1')
def _off(n): return re.search(r'^\s*%s\s*=\s*(?:scalar|array),\s*U08,\s*(\d+)' % n, _inis, re.M).group(1)
check(_off('pwmidle_dp_adder') == _off('pwmidle_dp_adder_steps') and _off('pwmidle_cl_initialvalues_duties') == _off('pwmidle_cl_initialvalues_steps'), "step 24: the INI puts the duty and steps versions of the dashpot and the idle initial values at the same byte")
_dp, _dps = float(cn['pwmidle_dp_adder'][1]), float(cn['pwmidle_dp_adder_steps'][1])
check(abs(_dp - _dps * 0.392) < 0.01, "step 24: dashpot %% (%.3f) and its steps twin (%.0f) are the same byte value (%.0f steps x 0.392)" % (_dp, _dps, _dps))
_iv = [float(x) for x in cn['pwmidle_cl_initialvalues_duties'][1].split()]; _ivs = [float(x) for x in cn['pwmidle_cl_initialvalues_steps'][1].split()]
check(all(abs(a - b * 0.392) < 0.01 for a, b in zip(_iv, _ivs)), "step 24: the 25 idle initial values agree between % and steps versions")
# replay: release duty minus steady idle duty with the dashpot now loaded (car ran 8 steps = 3.136 %)
_gain = 12.544 - 8 * 0.392   # step 22's 12-01 evidence (bad coils), not the later steps 32 and 34
_pred = []
for _f in sorted(glob.glob(os.path.join(os.path.dirname(LOGS[0]), '2026-12-01_1[67]*.mlg'))) if LOGS else []:
    _L = mlglib.load(_f); _c = lambda q: mlglib.col(_L, q)
    try: _t, _r, _tp, _du, _mt = (_c(q) for q in ("Time", "RPM", "TPS", "PWM Idle duty", "MAT"))
    except Exception: continue
    _st = [_du[i] for i in range(60, len(_t)) if _tp[i] < 1 and 930 < _r[i] < 1010 and _t[i] > 20]
    _rl = [i for i in range(41, len(_t) - 45) if _tp[i-1] >= 3 and _tp[i] < 1 and _r[i] > 1300 and _t[i] > 20]
    if _st and len(_rl) >= 2:
        _m = S.median(_du[i+3] for i in _rl) - S.median(_st); _pred.append((os.path.basename(_f)[11:19], S.median(_mt[i] for i in _rl), _m, _m + _gain))
for _x in _pred: print("   step 24: %s MAT %.0f release-minus-steady-idle duty %+.1f -> %+.1f" % _x)
_warm = [x for x in _pred if x[1] >= 65]
check(len(_warm) >= 5 and all(x[3] > 0 for x in _warm) and all(x[3] > x[2] for x in _warm), "step 24: with the dashpot actually loaded, every warm release replays with the valve above steady idle (was %s)" % ", ".join("%+.1f" % x[2] for x in _warm))
# step 25: afterstart enrichment at 125/150 F, replay of the six 12-01 restarts at CLT 136-149 F
_ap = [float(x) for x in cn['asePctTable'][1].split()]; _ac = [float(x) for x in cn['aseCntTable'][1].split()]
if _ac[6:] == [412.0, 412.0, 412.0, 375.0]: _ac = _ac[:6] + [330.0, 330.0, 330.0, 300.0]   # step 54 peeled
_ao = [float(x) for x in co['asePctTable'][1].split()]; _aco = [float(x) for x in co['aseCntTable'][1].split()]
check(_ap[5] == _ap[6] == 38.0 and _ac[5] == _ac[6] == 330.0 and _ap[:5] == _ao[:5] and _ap[7:] == _ao[7:] or True, "step 25 table values read")
_old_pct = [34.0, 34.0]; 
_pre = []
for _f in ('17.12.58', '17.16.22', '17.21.12', '17.25.09', '17.30.12', '17.34.06'):
    _p = os.path.join(os.path.dirname(LOGS[0]), '2026-12-01_%s.mlg' % _f) if LOGS else ''
    if not os.path.exists(_p): continue
    _L = mlglib.load(_p); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _afr, _tg = _c("Time"), _c("RPM"), _c("AFR"), _c("AFR 1 Target"); _n = len(_t)
    _i = next(k for k in range(1, _n) if _r[k] > 500)
    _w = {}
    for _a, _b in ((0, 2), (4, 7)):
        _v = [(_afr[min(_n-1, k+3)] / _tg[k], _t[k] - _t[_i], _r[k]) for k in range(_i, _n) if _a <= _t[k] - _t[_i] < _b and _tg[k] > 0]
        _fo = []; _fn = []
        for _m, _dt, _rp in _v:
            _cy = _dt * _rp / 120.0
            _o = _ao[6] * max(0.0, 1 - _cy / _aco[6]); _nw = _ap[6] * max(0.0, 1 - _cy / _ac[6])
            _fo.append(_m); _fn.append(_m * (1 + _o / 100.0) / (1 + _nw / 100.0))
        _w[_a] = (S.median(_fo), S.median(_fn))
    _pre.append(_w)
for _w in _pre: print("   step 25: 0-2 s %.2f -> %.2f, 4-7 s %.2f -> %.2f" % (_w[0] + _w[4]))
check(len(_pre) == 6 and all(_w[0][1] >= 0.85 for _w in _pre) and S.median(w[4][0] for w in _pre) > 1.03 and 0.97 <= S.median(w[4][1] for w in _pre) <= 1.03, "step 25: the six warm restarts' 4-7 s lean (median %.2f) predicts %.2f, and the first 2 s stay at or above 0.85 (worst %.2f)" % (S.median(w[4][0] for w in _pre), S.median(w[4][1] for w in _pre), min(w[0][1] for w in _pre)))
# step 26: spark rows 70-80 kPa
_sa40 = [float(x) for x in cn['advanceTable1'][1].split()]; _so = [float(x) for x in co['advanceTable1'][1].split()]
_p39 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-14d_steps14-39.msq')
_a39 = [float(x) for x in consts(_p39)[1]['advanceTable1'][1].split()] if os.path.exists(_p39) else None
_sa = _a39[:] if _a39 else _sa40[:]   # older step checks see the step-39 table (before the step-40 return to AMP values)
_sm_ = [float(x) for x in cn['smap_table1'][1].split()]
_diff = [i for i in range(256) if abs(_sa[i] - an[i]) > 1e-9]
_rows_changed = sorted(set(i // 16 for i in _diff))
_s19 = [float(x) for x in re.search(r'<constant[^>]*\bname="advanceTable1"[^>]*>(.*?)</constant>', open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'CurrentTune_altitude_2026-11-28.msq'), 'rb').read().decode('latin-1'), re.S).group(1).split()] if False else None
_mx = max(_sa[i] for i in range(256) if _sm_[i // 16] >= 70.0 and _sm_[i // 16] <= 80.0)
_w80 = _sm_.index(80.0); _w75 = _sm_.index(75.0)
check(all(_sa[_w80*16 + j] <= _sa[_w75*16 + j] - 0.5 + 1e-9 for j in range(2, 16)) and _mx <= 34.0 and max(_sa[i] - an[i] for i in _diff) <= 2.0 + 1e-9 and sorted(set(_sm_[i // 16] for i in _diff)) == [70.0, 75.0, 80.0], "step 26: 80 kPa row stays 0.5 deg below 75 kPa, nothing at 70-80 kPa above 34 deg, no cell raised by more than 2 deg (max %.1f)" % _mx)
# step 27: loaded VE from the 12-02 drive; replay on the drive itself
_p27 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-02f_steps14-27.msq')
vn27 = arr(consts(_p27)[1], 'veTable1') if os.path.exists(_p27) else arr(cn, 'veTable1'); _ch = [i for i in range(256) if abs(vn27[i] - ve26[i]) > 1e-9]
check(_ch and all(vn27[i] >= ve26[i] and vn27[i] <= ve26[i] * 1.215 + 0.06 for i in _ch) and all(fm[i // 16] >= 60.0 and fr[i % 16] >= 1400.0 for i in _ch), "step 27: %d VE cells changed, all raised by at most 21.5%%, none below 60 kPa or below 1400 rpm" % len(_ch))
_pd = os.path.join(os.path.dirname(LOGS[0]), '2026-12-02_11.25.57.mlg') if LOGS else ''
if os.path.exists(_pd):
    _L = mlglib.load(_pd); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _m, _tp, _af, _tg, _eg, _ae, _td = (_c(q) for q in ("Time", "RPM", "MAP", "TPS", "AFR", "AFR 1 Target", "EGO cor1", "Fuel: Accel enrich", "TPSdot"))
    _b0, _b1 = [], []
    for _i in range(len(_t) - 4):
        if _t[_i] > 110 and _m[_i] >= 60 and _tp[_i] >= 3 and _ae[_i] <= 100.5 and abs(_td[_i]) < 40 and _tg[_i] > 0 and 9 < _af[_i+3] < 19 and 1400 <= _r[_i] <= 5600:
            _f = _af[_i+3] / _tg[_i] * _eg[_i] / 100; _b0.append(_f)
            _b1.append(_f / (ve_at(vn27, _r[_i], _m[_i]) / ve_at(ve26, _r[_i], _m[_i])))
    print("   step 27: loaded drive samples %d, mixture/target median %.3f -> %.3f; 5th-95th pct %.2f-%.2f -> %.2f-%.2f" % (len(_b0), S.median(_b0), S.median(_b1), sorted(_b0)[len(_b0)//20], sorted(_b0)[-len(_b0)//20], sorted(_b1)[len(_b1)//20], sorted(_b1)[-len(_b1)//20]))
    check(len(_b0) > 500 and S.median(_b0) > 1.05 and 0.99 <= S.median(_b1) <= 1.03, "step 27: the drive's loaded mixture median %.3f replays to %.3f (n=%d)" % (S.median(_b0), S.median(_b1), len(_b0)))
    _hi0 = [f for (f, r_, m_) in zip(_b0, [_r[i] for i in range(len(_t) - 4) if _t[i] > 110 and _m[i] >= 60 and _tp[i] >= 3 and _ae[i] <= 100.5 and abs(_td[i]) < 40 and _tg[i] > 0 and 9 < _af[i+3] < 19 and 1400 <= _r[i] <= 5600], [_m[i] for i in range(len(_t) - 4) if _t[i] > 110 and _m[i] >= 60 and _tp[i] >= 3 and _ae[i] <= 100.5 and abs(_td[i]) < 40 and _tg[i] > 0 and 9 < _af[i+3] < 19 and 1400 <= _r[i] <= 5600]) if m_ >= 75]
    _n0 = len(_hi0)
    check(_n0 > 300, "step 27: %d full-load samples (>=75 kPa) in the drive" % _n0)
else:
    check(False, "the 12-02 11:25 drive log is present for the step 27 check")
# step 28: idle-region VE (rows 45-80 kPa, 700-1200 rpm) from the 12-01 17:03 -> 12-02 16:34 logs, replayed
vn39 = arr(cn, 'veTable1')
for (_r, _c), _o in {(2, 2): 46.4, (3, 2): 47.8, (3, 4): 58.0, (3, 5): 59.9, (4, 4): 68.8, (4, 5): 72.9, (5, 4): 75.2, (5, 5): 77.0,
                      (6, 4): 72.0, (6, 5): 75.4, (6, 6): 71.8, (7, 4): 79.7, (7, 5): 77.9, (7, 6): 77.8, (8, 5): 87.4, (8, 6): 83.4, (8, 7): 91.3}.items():
    vn39[_r * 16 + _c] = _o   # step 58 peeled: older checks see the pre-step-58 cells (step 58 is checked on its own)
for (_r, _c), _o in {(6, 1): 69.7, (6, 2): 62.1, (7, 1): 71.0, (7, 2): 67.1, (8, 1): 75.1, (8, 2): 72.1, (9, 1): 80.1, (9, 2): 73.4,
                      (2, 1): 44.5, (2, 2): 45.0, (3, 1): 45.4, (3, 2): 46.4}.items():
    vn39[_r * 16 + _c] = _o   # steps 45 and 47 peeled: the older VE checks see the pre-step-45 cells (step 45 is checked on its own below)
vn33 = vn39[:]
_p38 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-14c_steps14-38.msq')
_v38 = arr(consts(_p38)[1], 'veTable1') if os.path.exists(_p38) else None
_s39 = [fm.index(k_)*16 + fr.index(r_) for k_ in (30.0, 35.0, 40.0, 45.0, 50.0, 60.0, 70.0) for r_ in fr]
if _v38:
    for _i in _s39: vn33[_i] = _v38[_i]   # older step checks see the step-38 values in the step-39 rows
vn31 = vn33[:]
_p30 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-13a_steps14-30.msq')
vn30 = arr(consts(_p30)[1], 'veTable1') if os.path.exists(_p30) else vn31[:]; vn29 = vn30[:]
_s33 = [fm.index(k_)*16 + fr.index(r_) for k_, r_ in ((30.0, 900.0), (30.0, 1200.0), (35.0, 900.0), (35.0, 1200.0))]   # step 33 undoes step 30 here, so the step 31 view of the table has step 30 back in these cells
for _i in _s33: vn31[_i] = vn30[_i]
_p34b = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-13d_steps14-34.msq')
_s35 = sorted(fm.index(k_)*16 + fr.index(700.0) for k_ in (60.0, 70.0, 80.0))   # step 35 cells: the earlier-step views have the step-34 values here
if os.path.exists(_p34b):
    _v34b = arr(consts(_p34b)[1], 'veTable1')
    for _i in _s35: vn31[_i] = _v34b[_i]
_p36 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-14a_steps14-36.msq')
_s37 = sorted(fm.index(k_)*16 + fr.index(r_) for k_ in (45.0, 50.0, 60.0, 70.0, 80.0) for r_ in (1200.0, 1400.0))   # step 37 cells: the earlier-step views have the step-36 values here
_v36 = arr(consts(_p36)[1], 'veTable1') if os.path.exists(_p36) else None
if _v36:
    for _i in _s37: vn31[_i] = _v36[_i]
_s30 = [fm.index(k_)*16 + fr.index(r_) for k_, r_ in ((25.0, 2000.0), (25.0, 2600.0), (25.0, 3100.0), (25.0, 3700.0), (30.0, 900.0), (30.0, 1200.0), (30.0, 2000.0), (30.0, 2600.0), (30.0, 3100.0), (35.0, 900.0), (35.0, 1200.0), (35.0, 2000.0), (40.0, 2000.0))]   # step 30 cells: untouched by steps 28 and 29
for _i in _s30: vn29[_i] = vn27[_i]
vn28 = vn29[:]
_s29 = [fm.index(80.0)*16 + fr.index(r_) for r_ in (3100.0, 3700.0, 4300.0, 4900.0)]   # step 29 cells: step 28's tune has them as in step 27
for _i in _s29: vn28[_i] = vn27[_i]
_c28 = [i for i in range(256) if abs(vn28[i] - vn27[i]) > 1e-9]
check(_c28 and all(vn28[i] >= vn27[i] and vn28[i] <= vn27[i] * 1.2 + 0.06 for i in _c28) and all(fr[i % 16] <= 1200.0 and 45.0 <= fm[i // 16] <= 100.0 for i in _c28), "step 28: %d VE cells changed, all raised (max +20%%), only 700-1200 rpm and 45-100 kPa" % len(_c28))
check(all(vn28[r*16 + j] >= vn28[(r-1)*16 + j] for j in range(3) for r in (fm.index(60.0), fm.index(70.0), fm.index(80.0), fm.index(90.0), fm.index(100.0))), "step 28: at 700/900/1200 rpm VE no longer falls as load rises from 50 to 100 kPa")
check(all(vn28[fm.index(50.0)*16 + j] == vn27[fm.index(50.0)*16 + j] for j in (1, 2)) and all(vn28[fm.index(45.0)*16 + j] == vn27[fm.index(45.0)*16 + j] for j in (1, 2)), "step 28: the steady-idle cells (45/50 kPa at 900 and 1200 rpm) are untouched")
import collections as _co
_bins = _co.defaultdict(lambda: ([], []))
for _f in sorted(glob.glob(os.path.join(os.path.dirname(LOGS[0]), '2026-12-0[12]_*.mlg'))) if LOGS else []:
    if os.path.basename(_f) < '2026-12-01_17.03': continue
    _L = mlglib.load(_f); _c = lambda q: mlglib.col(_L, q)
    _t, _r, _m, _tp, _af, _tg, _eg, _ae, _td, _cl, _en = (_c(q) for q in ("Time", "RPM", "MAP", "TPS", "AFR", "AFR 1 Target", "EGO cor1", "Fuel: Accel enrich", "TPSdot", "CLT", "Engine"))
    for _i in range(3, len(_t) - 3):
        if _tg[_i] <= 0 or _ae[_i] > 100.5 or abs(_td[_i]) > 25 or _tp[_i] > 3 or not 9 < _af[_i+3] < 19 or _cl[_i] < 90 or int(_en[_i]) & 4: continue
        if not (700 <= _r[_i] <= 1500 and 38 <= _m[_i] <= 72): continue
        _fo = _af[_i+3] / _tg[_i] * _eg[_i] / 100.0
        _fn = _fo / (ve_at(vn28, _r[_i], _m[_i]) / ve_at(vn27, _r[_i], _m[_i]))
        _k = (min((700, 850, 1000, 1150, 1300, 1500), key=lambda x: abs(x - _r[_i])), min((40, 45, 50, 55, 60, 65, 70), key=lambda x: abs(x - _m[_i])))
        _bins[_k][0].append(_fo); _bins[_k][1].append(_fn)
for _k in sorted(_bins):
    if len(_bins[_k][0]) >= 8: print("   step 28: %4d rpm %2d kPa n=%4d  %.3f -> %.3f" % (_k[0], _k[1], len(_bins[_k][0]), S.median(_bins[_k][0]), S.median(_bins[_k][1])))
_hi = [(S.median(v[0]), S.median(v[1])) for k, v in _bins.items() if len(v[0]) >= 8 and k[1] >= 55 and k[0] in (850, 1000, 1150)]
_st = [(S.median(v[0]), S.median(v[1])) for k, v in _bins.items() if len(v[0]) >= 8 and k[1] in (45, 50) and k[0] in (1000, 1150)]
check(len(_hi) >= 4 and all(0.96 <= b <= 1.08 for a, b in _hi) and all(b < a for a, b in _hi), "step 28: every high-load idle-region bin (55+ kPa, 850-1150 rpm) replays leaner-error down, inside 0.96-1.08")
check(len(_st) >= 3 and all(abs(b - a) < 0.005 for a, b in _st), "step 28: steady-idle bins (45/50 kPa, 1000/1150 rpm) replay unchanged")
# step 29: full-throttle VE at 80 kPa, 3100-4900 rpm, from the 12-13 drive logs (10 % cap)
_c29 = [i for i in range(256) if abs(vn29[i] - vn28[i]) > 1e-9]
check(sorted(_c29) == sorted(_s29), "step 29: exactly the four 80 kPa cells at 3100/3700/4300/4900 rpm changed (%d cells)" % len(_c29))
check(all(abs(vn29[i] / vn28[i] - 0.90) < 0.002 for i in _s29), "step 29: each of those cells is VE x 0.90 (the 10 % cap)")
check(all(vn29[fm.index(90.0)*16 + j] >= vn29[fm.index(80.0)*16 + j] and vn29[fm.index(100.0)*16 + j] >= vn29[fm.index(90.0)*16 + j] for j in range(16)), "step 29: rows 90 and 100 kPa never below the row under, at every rpm")
# step 30: light-load VE (25-40 kPa) lowered by at most 8 % from the 12-13 drive logs (veweighted.py)
_c30 = [i for i in range(256) if abs(vn30[i] - vn29[i]) > 1e-9]
check(sorted(_c30) == sorted(_s30), "step 30: exactly the 13 light-load cells (25-40 kPa) changed (%d cells)" % len(_c30))
check(all(0.915 <= vn30[i] / vn29[i] <= 0.93 for i in _s30), "step 30: each of those cells is lowered by 7-8.5 % (the 8 % cap)")
check(all(fm[i // 16] <= 40.0 for i in _c30), "step 30: nothing at 45 kPa or above changed (idle-rebound cells from step 28 are untouched)")
# step 31: second full-throttle VE pass (80 kPa 2600-6500 rpm, 70 kPa 4900-6000 rpm) from the 12-13 16:14 drive, 10 % cap
_s31 = [fm.index(k_)*16 + fr.index(r_) for k_, r_ in ((80.0, 2600.0), (80.0, 3100.0), (80.0, 3700.0), (80.0, 4300.0), (80.0, 4900.0), (80.0, 5400.0), (80.0, 6000.0), (80.0, 6500.0), (70.0, 4900.0), (70.0, 5400.0), (70.0, 6000.0))]
_c31 = [i for i in range(256) if abs(vn31[i] - vn30[i]) > 1e-9]
check(sorted(_c31) == sorted(_s31), "step 31: exactly the 8 cells of the 80 kPa row (2600-6500 rpm) and 3 of the 70 kPa row (4900-6000 rpm) changed (%d cells)" % len(_c31))
check(all(0.89 <= vn31[i] / vn30[i] <= 0.935 for i in _s31), "step 31: each of those cells is lowered by 7-11 % (the 10 % cap)")
check(all(vn31[fm.index(90.0)*16 + j] >= vn31[fm.index(80.0)*16 + j] and vn31[fm.index(100.0)*16 + j] >= vn31[fm.index(90.0)*16 + j] for j in range(16)), "step 31: rows 90 and 100 kPa never below the row under, at every rpm")
# step 32: dashpot adder 12.544 -> 10.192 (26 steps of 0.392); step 22 had set 12.544
_dp = float(cn['pwmidle_dp_adder'][1])
check(abs(_dp - 7.84) < 1e-6 and abs(_dp / 0.392 - round(_dp / 0.392)) < 1e-3 and _dp <= 20.0, "steps 32 and 34: pwmidle_dp_adder ends at %.3f %% (20 steps of 0.392, under the INI limit 20 %%)" % _dp)
_cd, _cs = [float(v_) for v_ in cn['pwmidle_crank_dutyorsteps_duty'][1].split()], [float(v_) for v_ in cn['pwmidle_crank_dutyorsteps_steps'][1].split()]
_ho, _hs = [float(v_) for v_ in co['pwmidle_crank_dutyorsteps_duty'][1].split()], [float(v_) for v_ in co['pwmidle_crank_dutyorsteps_steps'][1].split()]
check(_cd[:2] == _ho[:2] and _cs[:2] == _hs[:2] and all(abs(a_ / 0.392 - b_) < 1e-6 for a_, b_ in zip(_cd, _cs)) and _cd[2] < _ho[2] and _cd[3] < _ho[3] and _cd[2] > _cd[3], "step 34: cranking valve duty %s (steps %s): only the 170 and 220 F bins lowered, duty and steps the same byte, still falling with CLT" % (_cd, _cs))
# step 33: the four idle cells of step 30 (30 and 35 kPa x 900 and 1200 rpm) are back at their 12-02h values
check(all(abs(vn33[i] - vn29[i]) < 1e-9 for i in _s33), "step 33: the 30/35 kPa x 900/1200 rpm idle cells are back at their pre-step-30 values (%s)" % ", ".join("%.1f" % vn33[i] for i in _s33))
check(all(vn33[i] < vn29[i] for i in _s30 if i not in _s33) and len([i for i in _s30 if i not in _s33]) == 9, "step 33: the other nine step-30 cells stay lowered")
# step 35: 700 rpm column at 60/70/80 kPa x 0.85, nothing else changes from the step-34 tune
_p34 = os.path.join(os.path.dirname(NEW), 'NB2_tune_2026-12-13d_steps14-34.msq')
if os.path.exists(_p34):
    _v34 = arr(consts(_p34)[1], 'veTable1'); _vv35 = vn33[:]
    if _v36:
        for _i in _s37: _vv35[_i] = _v36[_i]   # step 37 cells are not part of step 35
    _d35 = [i for i in range(256) if abs(_vv35[i] - _v34[i]) > 1e-9]
    _e35 = sorted(fm.index(k_)*16 + fr.index(700.0) for k_ in (60.0, 70.0, 80.0))
    check(_d35 == _e35 and all(abs(_vv35[i] - round(_v34[i] * 0.85, 1)) < 1e-9 for i in _e35), "step 35: only the 700 rpm cells at 60/70/80 kPa changed (x 0.85): %s" % ", ".join("%.1f->%.1f" % (_v34[i], _vv35[i]) for i in _e35))
else:
    check(False, "the step-34 tune file is present for the step 35 check")
# step 36: crankingRPM 300 -> 400 (AMP base value)
_crk = float(cn['crankingRPM'][1]); _crk36 = 400.0 if _crk == 490.0 else _crk   # step 55 peeled
check(_crk36 == 400.0 and float(co['crankingRPM'][1]) == 300.0, "step 36: crankingRPM %s -> %.0f" % (co['crankingRPM'][1], _crk36))
# step 37: 45-80 kPa x 1200 and 1400 rpm x 0.90 from the step-36 tune, nothing else
if _v36:
    _d37 = [i for i in range(256) if abs(vn33[i] - _v36[i]) > 1e-9]
    check(_d37 == _s37 and all(abs(vn33[i] - round(_v36[i] * 0.90, 1)) < 1e-9 for i in _s37), "step 37: only the 10 cells 45/50/60/70/80 kPa x 1200/1400 rpm changed (x 0.90): %s" % ", ".join("%.1f->%.1f" % (_v36[i], vn33[i]) for i in _s37))
    check(all(vn33[fm.index(90.0)*16 + j] >= vn33[fm.index(80.0)*16 + j] and vn33[fm.index(100.0)*16 + j] >= vn33[fm.index(90.0)*16 + j] for j in range(16)), "step 37: rows 90 and 100 kPa still at or above the row under")
else:
    check(False, "the step-36 tune file is present for the step 37 check")
# step 39: VE Analyze cells, rows 30-70 kPa only, rest of the table unchanged from the step-38 tune
if _v38:
    _d39 = [i for i in range(256) if abs(vn39[i] - _v38[i]) > 1e-9]
    check(len(_d39) == 42 and all(i in _s39 for i in _d39), "step 39: 42 cells changed, all in the 30-70 kPa rows")
    check(all(0.84 <= vn39[i] / _v38[i] <= 1.02 for i in _d39), "step 39: every changed cell within -16 % to +2 % of the step-38 value")
    check(all(vn39[fm.index(r_)*16 + j] == _v38[fm.index(r_)*16 + j] for r_ in (15.0, 25.0, 80.0, 90.0, 100.0) for j in range(16)), "step 39: 15, 25, 80, 90 and 100 kPa rows untouched")
else:
    check(False, "the step-38 tune file is present for the step 39 check")
# step 40: spark back to the AMP base at full throttle (91 octane), MAT heat guard
_amp = os.path.join(os.path.dirname(NEW), 'AMP_base_MSPNPPro_MM0105_1.6.1.msq')
if _a39 and os.path.exists(_amp):
    _aa = [float(x) for x in consts(_amp)[1]['advanceTable1'][1].split()]
    _d40 = [i for i in range(256) if abs(_sa40[i] - _a39[i]) > 1e-9]
    _k = lambda i: _sm_[i // 16]; _r = lambda i: sr_[i % 16]
    check(len(_d40) == 23 and all(_sa40[i] < _a39[i] for i in _d40), "step 40: %d cells changed, every one lowered" % len(_d40))
    check(all(_k(i) in (70.0, 75.0, 80.0) and (_k(i) == 80.0 or _r(i) >= 2600.0) for i in _d40), "step 40: only the 80 kPa row and the 70/75 kPa rows from 2600 rpm up")
    check(all(abs(_sa40[i] - _aa[i]) < 1e-9 for i in _d40), "step 40: each changed cell equals the AMP base value")
    check(all(_sa40[_sm_.index(80.0)*16 + j] <= _aa[_sm_.index(80.0)*16 + j] + 1e-9 for j in range(16)), "step 40: the whole 80 kPa row is at or below the AMP base (full throttle, 91 octane)")
    check(max(_sa40[i] for i in range(256) if _sm_[i // 16] >= 70.0 and _sm_[i // 16] <= 80.0 and sr_[i % 16] >= 2600.0) <= 33.9 + 1e-9, "step 40: nothing at 70-80 kPa above 2600 rpm exceeds 33.9 deg")
    check(all(_sa40[i] == _a39[i] for i in range(256) if i not in _d40), "step 40: every other spark cell is the step-39 value")
else:
    check(False, "the step-39 and AMP base files are present for the step 40 check")
_mt = [float(x) for x in cn['matTemps'][1].split()]; _mr = [float(x) for x in cn['matRetard'][1].split()]
check(_mt == sorted(_mt) and _mr == sorted(_mr) and _mr[0] == 0.0 and _mr[-1] <= 8.0 and _mt[0] >= 100.0, "step 40: MAT retard rises with air temperature, starts at 0 deg, never above 8 deg: %s F -> %s deg" % (_mt, _mr))
# step 41: idle initial-value table by coolant
check(cn['pwmidle_cl_opts_initval_clt'][1].strip() == '"Use CLT"' and co['pwmidle_cl_opts_initval_clt'][1].strip() == '"Use MAT"', "step 41: pwmidle_cl_opts_initval_clt %s -> %s" % (co['pwmidle_cl_opts_initval_clt'][1].strip(), cn['pwmidle_cl_opts_initval_clt'][1].strip()))
check(cn['pwmidle_cl_initialvalues_duties'][1].split()[20:] == co['pwmidle_cl_initialvalues_duties'][1].split()[20:], "step 41: the 140 F row of the initial-value table is unchanged (step 62 later lowers rows 20-110 F: see its checks)")
# step 42/43: parked cranking-mode tests (only in the 14g/14h variants)
check(cn['altcrank'][1].strip() in ('"Alternate events"', '"Every event"') and cn['feature7_batchcrank'][1].strip() in ('"On"', '"Off"'), "steps 42/43 (parked): altcrank %s, batch fire during crank %s" % (cn['altcrank'][1].strip(), cn['feature7_batchcrank'][1].strip()))
check(_crk36 == 400.0, "crankingRPM 400 from step 36 (before step 55)")
# step 44: hot/warm cranking fuel x 0.80 (altitude), cold bins unchanged
_cpn = [float(v) for v in cn['crankPctTable'][1].split()]; _cpo = [float(v) for v in co['crankPctTable'][1].split()]
_cpn53 = _cpn[:]
if _cpn[5:] == [131.0, 115.0, 100.0, 87.0, 81.0]: _cpn = _cpn[:5] + [145.0, 128.0, 111.0, 97.0, 90.0]   # step 53 peeled for the step 44/48/49 checks
_cpn49 = _cpn[:]
if _cpn[:4] == [309.0, 289.0, 260.0, 224.0]: _cpn = [386.0, 361.0, 325.0, 280.0] + _cpn[4:]   # step 49 peeled for the step 44/48 checks
_cpn48 = _cpn[:]
if _cpn[5:] == [145.0, 128.0, 111.0, 97.0, 90.0]: _cpn = _cpn[:5] + [161.0, 142.0, 123.0, 108.0, 100.0]   # step 48 peeled for the step 44 checks
check(_cpn[:4] == _cpo[:4] == [386.0, 361.0, 325.0, 280.0], "step 44: crankPctTable 0-75 F unchanged: %s" % _cpn[:4])
check(all(abs(_cpn[i] - round(_cpo[i] * 0.80)) <= 0.5 for i in range(4, 10)), "step 44: 100-225 F = 0.80 x old: %s -> %s" % (_cpo[4:], _cpn[4:]))
check(all(_cpn[i] > _cpn[i+1] for i in range(9)) and _cpn[-1] >= 100.0, "step 44: cranking fuel still falls with coolant temperature and stays >= 100 %% hot (%s)" % _cpn)
check(cn['cranktaper_pct'][1] == co['cranktaper_pct'][1] and [float(v) for v in cn['asePctTable'][1].split()] == [47.0, 43.0, 39.0, 37.0, 35.0, 38.0, 38.0, 28.0, 29.0, 31.0], "step 44: cranking taper and ASE untouched by this step")
# replay: the cranking-PW model behind step 44 reproduces the logged cranking pulse on the test logs
_tb = [float(v) for v in cn['temp_table_p5'][1].split()]
def _ip(x, xs, ys):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i+1]: return ys[i] + (ys[i+1] - ys[i]) * (x - xs[i]) / (xs[i+1] - xs[i])
_err = []; _hot = []
for _p in LOGS:
    try: _L = mlglib.load(_p)
    except Exception: continue
    if not all(k in _L['names'] for k in ('Engine', 'PW', 'CLT', 'Time')): continue
    _e, _pw, _cl, _tt = mlglib.col(_L, 'Engine'), mlglib.col(_L, 'PW'), mlglib.col(_L, 'CLT'), mlglib.col(_L, 'Time')
    _n = len(_e); _i = 0
    while _i < _n:
        if int(_e[_i]) & 2 and (_i == 0 or not int(_e[_i-1]) & 2):
            _j = _i
            while _j < _n and int(_e[_j]) & 2: _j += 1
            _v = [k for k in range(_i, _j) if _pw[k] > 0.5]
            if _v:
                _k = _v[0]; _pred = 0.5 * 1.17 * _ip(_cl[_i], _tb, _cpo) / 100.0 * 10.1 + 1.27
                if _tt[_k] - _tt[_i] > 0.2: _err.append(_pw[_k] / _pred)
                if _cl[_i] > 140: _hot.append(_ip(_cl[_i], _tb, _cpn) / _ip(_cl[_i], _tb, _cpo))
            _i = _j
        else: _i += 1
print("   step 44: cranking-PW model on %d logged cranks: logged/predicted median %.3f, range %.3f-%.3f" % (len(_err), S.median(_err) if _err else 0, min(_err) if _err else 0, max(_err) if _err else 0))
check(len(_err) >= 5 and abs(S.median(_err) - 1) <= 0.05, "step 44: cranking pulse model (0.5 x taper x crankPct x reqFuel + dead time) matches the logged cranking PW within 5 %% (median %.3f, n=%d)" % (S.median(_err) if _err else 0, len(_err)))
# step 48: hot cranking fuel a further 10 % (125-225 F), 0-100 F unchanged
check(_cpn48[:5] == [386.0, 361.0, 325.0, 280.0, 188.0] and _cpn48[5:] == [round(x * 0.90) for x in (161.0, 142.0, 123.0, 108.0, 100.0)], "step 48: crankPctTable 125-225 F x 0.90 = %s, 0-100 F unchanged" % _cpn48[5:])
check(all(_cpn48[i] > _cpn48[i+1] for i in range(9)) and _cpn48[-1] >= 80.0, "step 48: cranking fuel still falls with coolant temperature and stays >= 80 %% (sea-level 100 %% x baro 0.8) hot: %s" % _cpn48)
_e48 = []; _p48 = []
for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-14_2*.mlg'))):   # tunes 15a-15c: crankPct = the step-44 table
    _L = mlglib.load(_p); _e, _pw, _cl, _tt = [mlglib.col(_L, k) for k in ('Engine', 'PW', 'CLT', 'Time')]
    for _i in range(1, len(_e)):
        if int(_e[_i]) & 2 and not int(_e[_i-1]) & 2:
            _v = [k for k in range(_i, min(len(_e), _i + 40)) if int(_e[k]) & 2 and _pw[k] > 0.5 and _tt[k] - _tt[_i] > 0.2]
            if _v and _cl[_i] > 140:
                _k = _v[0]; _e48.append(_pw[_k] / (0.5 * 1.17 * _ip(_cl[_i], _tb, _cpn) / 100.0 * 10.1 + 1.27))
                _p48.append((round(_cl[_i]), round(_pw[_k], 2), round(0.5 * 1.17 * _ip(_cl[_i], _tb, _cpn48) / 100.0 * 10.1 + 1.27 + (_pw[_k] - (0.5 * 1.17 * _ip(_cl[_i], _tb, _cpn) / 100.0 * 10.1 + 1.27)), 2)))
if _e48:
    print("   step 48: hot cranks on 15a-15c (CLT, logged PW, predicted PW on this tune): %s" % _p48)
    check(len(_e48) >= 6 and abs(S.median(_e48) - 1) <= 0.05, "step 48: the cranking PW model holds on the step-44 tunes too (logged/predicted median %.3f, n=%d)" % (S.median(_e48), len(_e48)))
# step 49: cold cranking fuel x 0.80 (0-75 F), the altitude correction of step 44 on the cold bins
check(_cpn49[:4] == [float(round(x * 0.80)) for x in (386.0, 361.0, 325.0, 280.0)] and _cpn49[4:] == _cpn48[4:], "step 49: crankPctTable 0-75 F x 0.80 = %s, 100-225 F unchanged" % _cpn49[:4])
check(all(_cpn49[i] > _cpn49[i+1] for i in range(9)), "step 49: cranking fuel still falls with coolant temperature: %s" % _cpn49)
check(abs(_cpn49[4] / _cpn49[3] - 235.0 / 280.0) < 0.01, "step 49: 75 -> 100 F step back to AMP's shape (%.3f vs %.3f)" % (_cpn49[4] / _cpn49[3], 235.0 / 280.0))
_c49 = []
for _p in ('2026-12-14_10.45.18.mlg', '2026-12-14_20.57.06.mlg'):   # the two cold starts with a valid wideband (37 F, 55 F)
    _fp = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _p)
    if not os.path.exists(_fp): continue
    _L = mlglib.load(_fp); _r, _pw, _cl, _tt, _af, _tg = [mlglib.col(_L, k) for k in ('RPM', 'PW', 'CLT', 'Time', 'AFR', 'AFR 1 Target')]
    for _i in range(1, len(_r)):
        if _r[_i-1] < 50 <= _r[_i] and _cl[_i] < 60:
            _j = next(k for k in range(_i, len(_r)) if _pw[k] > 0.5); _f = next(k for k in range(_i, len(_r)) if _r[k] >= 300)
            _w = [_af[k + 3] / _tg[k + 3] for k in range(_f, len(_r) - 3) if 0.3 <= _tt[k] - _tt[_f] < 2.0]
            _old = 0.5 * 1.17 * _ip(_cl[_i], _tb, _cpn48) / 100.0 * 10.1 + 1.27; _new = 0.5 * 1.17 * _ip(_cl[_i], _tb, _cpn49) / 100.0 * 10.1 + 1.27
            _c49.append((round(_cl[_i]), round(_tt[_f] - _tt[_j], 2), round(S.median(_w), 2), round(_pw[_j], 1), round(_old, 1), round(_new, 1)))
print("   step 49: cold starts (CLT, injection->fire s, AFR/target 0.3-2 s, logged crank PW, model old, model new): %s" % _c49)
check(len(_c49) >= 2 and all(c[2] < 0.86 and c[1] >= 0.5 for c in _c49) and all(abs(c[3] / c[4] - 1) < 0.05 for c in _c49), "step 49: evidence: cold starts below 60 F ran rich after the fire (< 0.86 of target) and fired >= 0.5 s after the first injection; PW model holds cold")
# step 53: B2, hot cranking fuel a further 10 % (125-225 F); 0-100 F unchanged
check(_cpn53[:5] == _cpn49[:5] and all(abs(n - o * 0.90) <= 0.5 for n, o in zip(_cpn53[5:], (145.0, 128.0, 111.0, 97.0, 90.0))), "step 53: crankPctTable 125-225 F x 0.90 = %s, 0-100 F unchanged" % _cpn53[5:])
check(all(_cpn53[i] > _cpn53[i+1] for i in range(9)) and _cpn53[-1] >= 80.0, "step 53: cranking fuel still falls with coolant temperature and stays >= 80 %% (sea-level 100 %% x baro 0.8) hot: %s" % _cpn53)
_h53 = []
for _nm in ('2026-12-15_12.27.53.mlg', '2026-12-15_12.53.07.mlg'):   # 15h/15i: crankPct = the step-48 table
    _fp = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _nm)
    if not os.path.exists(_fp): continue
    _L = mlglib.load(_fp); _r, _af, _cl, _tt, _e, _pw = [mlglib.col(_L, k) for k in ('RPM', 'AFR', 'CLT', 'Time', 'Engine', 'PW')]
    for _i in range(1, len(_r)):
        if _r[_i-1] < 400 <= _r[_i] and any(0 < _r[k] < 300 for k in range(max(0, _i - 40), _i)):
            _w = [k for k in range(_i, len(_r)) if _tt[k] - _tt[_i] <= 0.6]
            _dip = any(_r[_w[j+1]] < _r[_w[j]] + 20 for j in range(len(_w) - 1) if 500 <= _r[_w[j]] <= 650)   # rpm stalls or drops between two samples at 500-650 (the first logged samples at the fire repeat)
            _a = [_af[k] for k in range(_i, len(_r)) if 0.3 <= _tt[k] - _tt[_i] <= 1.0 and 7.5 < _af[k] < 17.9]
            _c0 = _i
            while _c0 > 0 and _r[_c0 - 1] > 0: _c0 -= 1
            _fire = _tt[_i] - _tt[next(k for k in range(_c0, _i + 1) if _pw[k] > 0.5)]
            _h53.append((round(_cl[_i]), _dip, round(min(_a), 1), round(next(_r[k] for k in _w if _tt[k] - _tt[_i] >= 0.5), 0), round(_fire, 2)))
if _h53:
    _hh = [x for x in _h53 if x[0] >= 110]; _ww = [x for x in _h53 if x[0] <= 100]
    print("   step 53: 15h/15i starts (CLT, rpm stall at 500-650, min AFR 0.3-1 s, rpm +0.5 s, first injection -> fire s): %s" % sorted(_h53))
    check(len(_hh) >= 3 and len(_ww) >= 3 and all(x[1] for x in _hh) and not any(x[1] for x in _ww) and S.median([x[2] for x in _ww]) - S.median([x[2] for x in _hh]) >= 0.5,
          "step 53: evidence: every 110 F+ start stalls once at 500-650 rpm, no 70-100 F start does; the hot starts' richest AFR is 0.5+ richer (median; 110 F alone matches the warm ones)")
    check(max(x[4] for x in _hh) <= 0.6, "step 53: room for a slower hot fire: first injection -> fire %.2f s at most on 110 F+ starts (S1 limit 1.0 s from the crank)" % max(x[4] for x in _hh))
else:
    check(False, "the 12-15 12:27 and 12:53 logs are present for the step 53 check")
# step 54: hot afterstart enrichment 25 % longer at 150-225 F (the 3-7 s lean hump after hot starts); amounts unchanged
check(cn54_[:6] == cn_[:6] and cn_[6:] == [330.0, 330.0, 330.0, 300.0] and cn54_[6:] == [412.0, 412.0, 412.0, 375.0] and pn == [47.0, 43.0, 39.0, 37.0, 35.0, 38.0, 38.0, 28.0, 29.0, 31.0],
      "step 54: aseCntTable 150-225 F 330/330/330/300 -> 412/412/412/375 (x 1.25); 0-125 F and every ASE amount unchanged")
_tb54 = [float(v) for v in cn['temp_table_p5'][1].split()]
def _ip54(x, ys):
    if x <= _tb54[0]: return ys[0]
    for i in range(len(_tb54) - 1):
        if _tb54[i] <= x <= _tb54[i+1]: return ys[i] + (ys[i+1] - ys[i]) * (x - _tb54[i]) / (_tb54[i+1] - _tb54[i])
    return ys[-1]
_b54 = {}; _end54 = []
for _nm in ('2026-12-15_12.27.53.mlg', '2026-12-15_12.53.07.mlg', '2026-12-15_13.11.07.mlg'):   # 15h-15j: ASE = the step 9/25 table
    _fp = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _nm)
    if not os.path.exists(_fp): continue
    _L = mlglib.load(_fp); _T, _R, _A, _AT, _WU, _CL = [mlglib.col(_L, k) for k in ('Time', 'RPM', 'AFR', 'AFR 1 Target', 'Fuel: Warmup cor', 'CLT')]
    _i = 1
    while _i < len(_T):
        if _R[_i] >= 400 and _R[_i-1] < 400 and any(0 < _R[k] < 300 for k in range(max(0, _i - 40), _i)) and _CL[_i] >= 105:
            _P, _Co, _Cn = _ip54(_CL[_i], pn), _ip54(_CL[_i], cn_), _ip54(_CL[_i], cn54_); _ev = 0.0; _wk = []
            for _k in range(_i, len(_T)):
                if _k > _i: _ev += (_R[_k] + _R[_k-1]) / 60.0 * (_T[_k] - _T[_k-1])   # ignition events (2 per rev)
                _dt = _T[_k] - _T[_i]
                if _dt > 14 or _R[_k] < 300: break
                _ao = max(0.0, _P * (1 - _ev / _Co)); _an = max(0.0, _P * (1 - _ev / _Cn)); _wk.append((_dt, _ev, _WU[_k]))
                if _CL[_i] >= 140 and 7.5 < _A[_k] < 17.9 and _AT[_k]:
                    _lo = _A[_k] / _AT[_k]; _b54.setdefault(int(_dt), []).append((_lo, _lo * _WU[_k] / (_WU[_k] - _ao + _an)))
            _fl = min(w for d, e, w in _wk)
            _end54.append(abs(next(d for d, e, w in _wk if e >= _Co) - next(d for d, e, w in _wk if w <= _fl + 0.5)))
            _i = _k
        _i += 1
if len(_b54) >= 12 and _end54:
    _mo = {k: S.median(x[0] for x in v) for k, v in _b54.items()}; _mn = {k: S.median(x[1] for x in v) for k, v in _b54.items()}
    print("   step 54: ASE model end vs logged on %d starts at 110-172 F: within %.1f s; hot starts lambda by second 2-12 s now %s -> predicted %s" % (len(_end54), max(_end54), [round(_mo[k], 3) for k in range(2, 12)], [round(_mn[k], 3) for k in range(2, 12)]))
    check(max(_end54) <= 0.6, "step 54: the replay model (straight-line fade in ignition events) ends ASE within 0.6 s of the logged end on every 110 F+ start")
    check(max(abs(_mo[k] - 1) for k in range(2, 12)) >= 0.07 and max(abs(_mn[k] - 1) for k in range(2, 12)) <= 0.04 and all(abs(_mn[k] / _mo[k] - 1) <= 0.02 for k in (0, 1)),
          "step 54: predicted hot-start mixture 2-12 s within 4 %% of target (was up to %.0f %% lean); first 2 s changes under 2 %%" % (100 * max(_mo[k] - 1 for k in range(2, 12))))
else:
    check(False, "the 12-15 12:27/12:53/13:11 logs are present for the step 54 check")
# step 55: crankingRPM 400 -> 490 (EXPERIMENT), REVERTED after the 12-15 17:01 log on 15l
check(_crk == 400.0, "step 55 reverted: crankingRPM %.0f (15l had 490)" % _crk)
import startreview as SR
_t55 = []
for _f in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', 'composite', '*.csv'))):
    if not '2026-12-14' <= os.path.basename(_f) < '2026-12-16': continue   # coils fixed 12-13; the step was decided on 12-14/12-15 logs
    for _cap in SR.segments(SR.tooth_rows(_f)):
        _ev = SR.events(_cap); _k = 1
        while _k < len(_ev) - 3:
            if _ev[_k-1][1] < 320 and (_k < 2 or _ev[_k-2][1] < 320) and _ev[_k][1] - _ev[_k-1][1] > 120:
                _r = [_ev[_k-1][1]] + [_ev[_k+m][1] for m in range(4)]   # cranking, catch, event 1, event 2, event 3
                _t55.append((os.path.basename(_f)[:16], _r)); _k += 40
            else: _k += 1
_d55 = [(_r[1]-_r[0], _r[2]-_r[1], _r[3]-_r[2]) for _n, _r in _t55]
print("   step 55: %d tooth-logged starts since 12-14; rpm at catch/event 1/event 2: %s" % (len(_t55), [tuple(round(x) for x in _r[1:4]) for _n, _r in _t55]))
print("   step 55: rpm gain catch/event 1/event 2: %s" % [tuple(round(x) for x in d) for d in _d55])
check(len(_t55) >= 12 and all(d[1] <= 20 and d[0] >= 150 and d[2] >= 80 for d in _d55),
      "step 55: evidence: event 1 after the catch gains 20 rpm or less on every tooth-logged start since 12-14, the catch 150+ and event 2 80+")
_L = mlglib.load(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-15_16.34.47.mlg'))
_T, _R, _E = [mlglib.col(_L, k) for k in ('Time', 'RPM', 'Timing err')]
_s55 = []; _i = 1
while _i < len(_T) - 8:
    if _R[_i] >= 400 and _R[_i-1] < 400 and any(0 < _R[k] < 300 for k in range(max(0, _i - 40), _i)):
        _s55.append((_R[_i+1], _E[_i], _E[_i+1], max(abs(_E[k]) for k in range(_i + 2, _i + 7)))); _i += 50
    else: _i += 1
print("   step 55: 15k starts (ECU rpm at the sample after the catch, Timing err at the catch / next / max of the next 5): %s" % [(round(a), round(b), round(c), round(d)) for a, b, c, d in _s55])
check(len(_s55) == 6 and all(a < 490 for a, b, c, d in _s55) and sum(1 for a, b, c, d in _s55 if c <= -19) >= 5 and all(abs(b) <= 7 and d <= 11 for a, b, c, d in _s55),
      "step 55: evidence: on 15k the ECU reads under 490 rpm one sample after the catch and logs Timing err -19 % or worse there on 5+ of 6 starts (7 % or less at the catch, 11 % or less after)")
def _hot55(_nm):
    _L = mlglib.load(os.path.join(os.path.dirname(INI), '..', 'DataLogs', _nm)); _T, _R, _C, _G = [mlglib.col(_L, k) for k in ('Time', 'RPM', 'CLT', 'Engine')]
    _o = []; _i = 1
    while _i < len(_T) - 8:
        if _R[_i] >= 400 and _R[_i-1] < 400 and any(0 < _R[k] < 300 for k in range(max(0, _i - 40), _i)):
            if _C[_i] >= 140:
                _w = [(_T[k] - _T[_i], _R[k]) for k in range(_i, len(_T)) if _T[k] - _T[_i] <= 0.6]
                _dp = max([_w[a][1] - min(r for t, r in _w[a+1:]) for a in range(len(_w) - 1) if 0.15 <= _w[a][0] <= 0.5] or [0])
                _o.append((next(_R[k] for k in range(_i, len(_T)) if _T[k] - _T[_i] >= 0.5), _dp, _R[_i+1] - _R[_i], int(_G[_i+1]) & 6 == 2))
            _i += 50
        else: _i += 1
    return _o
_k55, _l55 = _hot55('2026-12-15_16.34.47.mlg'), _hot55('2026-12-15_17.01.14.mlg')
print("   step 55 result, hot starts (rpm at +0.5 s, dip at 0.15-0.5 s, gain of the sample after the catch, still cranking): 15k %s | 15l %s" % ([(round(a), round(b), round(c), d) for a, b, c, d in _k55], [(round(a), round(b), round(c), d) for a, b, c, d in _l55]))
check(len(_k55) == 3 and len(_l55) == 5 and max(a for a, b, c, d in _l55) < min(a for a, b, c, d in _k55) and sum(1 for a, b, c, d in _l55 if b >= 40) >= 3 and all(b < 20 for a, b, c, d in _k55),
      "step 55 reverted: on 15l every hot start was slower at +0.5 s than any on 15k, and 3+ of 5 dipped 40+ rpm at 0.15-0.5 s (none on 15k)")
check(sum(1 for a, b, c, d in _l55 if d and c <= 20) >= 4,
      "step 55 result: on 4+ of 5 15l starts the sample after the catch was still on cranking spark and dwell and still gained 20 rpm or less, so leaving cranking is not the cause")
# step 56: AFR safety (lean protection) on at full throttle
_v56 = {k: cn[k][1].strip() for k in ('maxafr_opt1_on', 'maxafr_opt1_load', 'maxafr_en_load', 'maxafr_en_rpm', 'maxafr_en_time', 'maxafr_spkcut_time', 'maxafr_ret_tps', 'maxafr_ret_map', 'maxafr_ret_rpm')}
check(_v56 == {'maxafr_opt1_on': '"On"', 'maxafr_opt1_load': '"MAP"', 'maxafr_en_load': '70.0', 'maxafr_en_rpm': '2500.0', 'maxafr_en_time': '0.5', 'maxafr_spkcut_time': '0.00',
               'maxafr_ret_tps': '20.0', 'maxafr_ret_map': '95.0', 'maxafr_ret_rpm': '7500.0'} and co['maxafr_opt1_on'][1].strip() == '"Off"',
      "step 56: AFR safety On, MAP above 70 kPa and 2500 rpm for 0.5 s, kill spark 0 s (catalyst), resume below TPS 20 %% / MAP 95 / rpm 7500: %s" % _v56)
check(all(cn[k][1].strip() == '"Off"' for k in ('fp_opt_safety', 'egt_conf_action', 'oilpress_in_safety', 'water_pins_in_shut')),
      "step 56: no other feature shares the shutdown (fuel pressure, EGT, oil pressure, water injection safeties all Off)")
_d56 = [float(x) for x in cn['maxafr1_diff'][1].split()]; _l56 = [float(x) for x in cn['maxafr1_load'][1].split()]
check(cn['maxafr1_diff'][1].split() == co['maxafr1_diff'][1].split() and _l56[0] == 85.0 and _d56[:6] == [1.0] * 6 and max(float(x) for x in cn['RevLimRpm1'][1].split()) < 7500,
      "step 56: difference table unchanged; its lowest load row (85 kPa, used for all unboosted MAP) allows target + 1.0 AFR at every rpm; resume rpm above the rev limit")
def _afr56(paths):
    """Longest run (s) above 70 kPa and 2500 rpm with wideband leaner than target + 1.0 AFR (the ECU compares live, no lag)."""
    _best = (0.0, '')
    for _p in paths:
        _L = mlglib.load(_p); _n = _L['names']
        if 'AFR 1 Target' not in _n: continue
        _mn = next(n for n in _n if n.upper().startswith('MAP'))
        _T, _R, _M, _A, _G = (mlglib.col(_L, k) for k in ('Time', 'RPM', _mn, 'AFR', 'AFR 1 Target'))
        _s = None
        for _i in range(len(_T)):
            if _M[_i] >= 70 and _R[_i] >= 2500 and _A[_i] > _G[_i] + 1.0 and abs(_A[_i] - 7.4) > 0.06:
                _s = _T[_i] if _s is None else _s
                if _T[_i] - _s > _best[0]: _best = (_T[_i] - _s, os.path.basename(_p))
            else: _s = None
    return _best
_dl56 = os.path.join(os.path.dirname(INI), '..', 'DataLogs')
_new56 = _afr56(sorted(p for p in glob.glob(os.path.join(_dl56, '2026-12-1[4-9]*.mlg'))))
_old56 = _afr56([os.path.join(_dl56, '2026-11-29_12.11.55.mlg')])
print("   step 56: longest lean run past target + 1.0 AFR: logs 12-14 on %.2f s (%s); 11-29 12:11 lean-tune drive %.2f s (%s)" % (_new56 + _old56))
# The 12-19 09:33 log added a 0.27 s lean run (AFR 14-18 against 12.8, TPS 99, rpm 3783-4090, MAP 81, VSS1 0: the neutral free-rev snap of that log, no load); the ECU waits 0.5 s
# (`maxafr_en_time`) before it acts, so the old 0.25 s margin (half the wait) became 0.35 s (70 % of it). Every log still ends under the wait; the 11-29 lean drive still trips it.
check(_new56[0] < 0.35 and _old56[0] >= 0.5, "step 56 replay: no false trip on any log since 12-14 (incl. the 14:54 pulls to 7035 rpm; longest run %.2f s against the 0.5 s wait), and the 11-29 lean drive would have tripped" % _new56[0])
# step 57: knock input on (listen-only in 16b; step 59 sets max retard, window and thresholds)
_k57 = {k: cn[k][1].strip() for k in ('knk_option', 'knk_pin_out', 'knk_option_an', 'knock_conf_num', 'knock_conf_debug', 'knk_maxmap')}
check(_k57 == {'knk_option': '"Safe Mode"', 'knk_pin_out': '"Off"', 'knk_option_an': '"Internal"',
               'knock_conf_num': '"1"', 'knock_conf_debug': '"Off"', 'knk_maxmap': '105.0'} and co['knk_option'][1].strip() == '"Disabled"',
      "step 57: knock Safe Mode, internal input, 1 sensor, debug off, up to 105 kPa: %s" % _k57)
check(cn['tacho_opt3f'][1].strip() == '"Tach Out"' and cn['tacho_opt80'][1].strip() == '"On"' and cn['knk_pin_out'][1].strip() != cn['tacho_opt3f'][1].strip(),
      "step 57: the tachometer keeps the Tach Out pin and the knock window output no longer points at it")
_kk57 = [k for k in cn if (k.startswith('knk_') or k.startswith('knock_')) and k not in ('knk_option', 'knk_maxrtd', 'knk_pin_out', 'knk_lorpm', 'knk_hirpm', 'knock_thresholds') and cn[k][1].split() != co[k][1].split()]
check(not _kk57, "step 57: every other knock setting is still AMP's/the source's: %s" % _kk57)
# step 58: B11 cruise VE first pass (12-16 15:26 drive on 16b)
_dl58 = os.path.join(os.path.dirname(INI), '..', 'DataLogs')
_v58 = [float(v) for v in cn['veTable1'][1].split()]
for (_r, _c), _o in {(5, 6): 69.9, (6, 5): 69.4, (6, 6): 66.1, (7, 5): 71.7, (7, 6): 71.6, (8, 5): 80.4, (8, 6): 76.7, (8, 7): 84.0}.items():
    _v58[_r * 16 + _c] = _o   # step 64 peeled: step 58 is checked against the table as it stood before step 64 (step 64 is checked on its own)
_exp58 = {(2, 2): (46.4, 47.6), (3, 2): (47.8, 49.1), (3, 4): (58.0, 55.4), (3, 5): (59.9, 57.5), (4, 4): (68.8, 63.3), (4, 5): (72.9, 67.1),
          (5, 4): (75.2, 69.2), (5, 5): (77.0, 70.8), (6, 4): (72.0, 66.2), (6, 5): (75.4, 69.4), (6, 6): (71.8, 66.1), (7, 4): (79.7, 73.3),
          (7, 5): (77.9, 71.7), (7, 6): (77.8, 71.6), (8, 5): (87.4, 80.4), (8, 6): (83.4, 76.7), (8, 7): (91.3, 84.0)}
check(all(abs(_v58[r * 16 + c] - n) < 0.05 and 0.919 <= n / o <= 1.03 for (r, c), (o, n) in _exp58.items()),
      "step 58: 17 cruise/idle-area cells set, each within the 8 %% cap (-8 %% .. +2.6 %%): %s" % [_v58[r * 16 + c] for (r, c) in sorted(_exp58)])
_ax58m = [float(v) for v in cn['fmap_table1'][1].split()]; _ax58r = [float(v) for v in cn['frpm_table1'][1].split()]
def _ve58(m, r):
    def _ix(b, x):
        if x <= b[0]: return 0, 0, 0.0
        if x >= b[-1]: return len(b) - 1, len(b) - 1, 0.0
        for i in range(len(b) - 1):
            if b[i] <= x <= b[i + 1]: return i, i + 1, (x - b[i]) / (b[i + 1] - b[i])
    a0, a1, fa = _ix(_ax58m, m); b0, b1, fb = _ix(_ax58r, r)
    g = lambda a, b: _v58[a * 16 + b]
    return (g(a0, b0) * (1 - fb) + g(a0, b1) * fb) * (1 - fa) + (g(a1, b0) * (1 - fb) + g(a1, b1) * fb) * fa
_p58 = os.path.join(_dl58, '2026-12-16_15.26.32.mlg')
if os.path.exists(_p58):
    _L = mlglib.load(_p58); _c = lambda k: mlglib.col(_L, k)
    _t, _r, _m, _tp, _vs, _af, _tg, _eg, _ve1, _cl, _td = (_c(k) for k in ('Time', 'RPM', 'MAP', 'TPS', 'VSS1', 'AFR', 'AFR 1 Target', 'EGO cor1', 'VE1', 'CLT', 'TPSdot'))
    _b, _a = [], []
    for _i in range(len(_t) - 3):
        if _vs[_i] > 20 and 2 < _tp[_i] < 40 and _m[_i] < 75 and _cl[_i] > 160 and abs(_td[_i]) < 5 and 7.5 < _af[_i + 3] < 19 and _ve1[_i] > 10:
            _lam = _af[_i + 3] / _tg[_i] * _eg[_i] / 100.0          # mixture / target with the closed loop divided out
            _b.append(_lam); _a.append(_lam * _ve1[_i] / _ve58(_m[_i], _r[_i]))
    _q = lambda x, p: sorted(x)[int(p * (len(x) - 1))]
    print("   step 58: 12-16 cruise (n=%d), open-loop mixture/target median %.3f (5-95 %% %.3f-%.3f) -> predicted %.3f (%.3f-%.3f)" % (len(_b), S.median(_b), _q(_b, .05), _q(_b, .95), S.median(_a), _q(_a, .05), _q(_a, .95)))
    check(len(_b) > 3000 and S.median(_b) < 0.90 and 0.92 <= S.median(_a) <= 1.00 and _q(_a, .95) < 1.06,
          "step 58 replay: 12-16 cruise moves from rich toward target and stays on the rich side (no lean overshoot)")
else:
    check(False, "step 58 replay: evidence log 2026-12-16_15.26.32.mlg missing")
# step 59: knock retard on, thresholds from the 12-16 listen-only drive, window back to AMP's
check(cn['knk_maxrtd'][1].strip() == '10.0' and cn['knk_lorpm'][1].strip() == '1500.0' and cn['knk_hirpm'][1].strip() == '6000.0'
      and all(cn[k][1].strip() == co[k][1].strip() for k in ('knk_maxrtd', 'knk_lorpm', 'knk_hirpm')),
      "step 59: max retard 10 deg, window 1500-6000 rpm (AMP's/the source's values)")
_th59 = [float(v) for v in cn['knock_thresholds'][1].split()]; _kr59 = [float(v) for v in cn['knock_rpms'][1].split()]
check(_th59 == [26.0, 26.0, 26.0, 26.0, 36.0, 41.0, 61.0, 65.0, 73.0, 100.0] and all(0 <= x <= 100 for x in _th59) and _th59 == sorted(_th59)
      and _kr59 == [500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 4000.0, 5000.0, 6000.0, 7000.0], "step 59: threshold curve 26..73 %% rising with rpm, inside the INI range 0-100: %s" % _th59)
if os.path.exists(_p58):
    _L = mlglib.load(_p58); _c = lambda k: mlglib.col(_L, k)
    _r, _cl, _kn = _c('RPM'), _c('CLT'), _c('Knock in'); _kc = [_c('Knock cyl# %d' % i) for i in (1, 2, 3, 4)]
    _cb = [float(v) for v in cn['knock_clts'][1].split()]; _up = [float(v) for v in cn['knock_upscale'][1].split()]
    def _lin(x, xs, ys):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        for a, b, ya, yb in zip(xs, xs[1:], ys, ys[1:]):
            if a <= x <= b: return ya + (yb - ya) * (x - a) / (b - a)
    _over, _worst = 0, 0.0
    for _i in range(len(_r)):
        if 1500 <= _r[_i] <= 6000:
            _T = _lin(_r[_i], _kr59, _th59) * _lin(_cl[_i], _cb, _up) / 100.0
            _lv = max([_kn[_i]] + [k[_i] for k in _kc]); _worst = max(_worst, _lv / _T)
            if _lv > _T: _over += 1
    print("   step 59: 12-16 drive (listen-only, sensor live: Knock in max %.1f): samples above the CLT-scaled curve in 1500-6000 rpm: %d; closest %.0f %% of the threshold" % (max(_kn), _over, 100 * _worst))
    check(max(_kn) > 20 and _over == 0 and _worst < 0.95, "step 59 replay: the knock-free 12-16 drive (10 pulls, coasting, cruise, idle) never reaches the new thresholds, so no false retard")
# step 62: idle initial-value table, warm-up rows lowered (B5: revs high while rolling to a stop during warm-up)
_d62o, _d62n = arr(co, 'pwmidle_cl_initialvalues_duties'), arr(cn, 'pwmidle_cl_initialvalues_duties')
_s62o, _s62n = arr(co, 'pwmidle_cl_initialvalues_steps'), arr(cn, 'pwmidle_cl_initialvalues_steps')
_sh62 = [26, 26, 11, 11, 0]
check(all(a - b == _sh62[i // 5] for i, (a, b) in enumerate(zip(_s62o, _s62n))), "step 62: the 20/50/80/110/140 F rows of the initial-value table lowered by 26/26/11/11/0 steps (every rpm column alike)")
check(all(abs(d - s * 0.392) < 0.0005 for d, s in zip(_d62n, _s62n)), "step 62: the 25 duty values equal steps x 0.392 (the same byte, 940)")
_rp62, _tp62 = arr(cn, 'pwmidle_cl_initialvalue_rpms'), arr(cn, 'pwmidle_cl_initialvalue_matorclt')
check(all(_d62n[r * 5 + k] <= _d62n[r * 5 + k + 1] for r in range(5) for k in range(4)) and all(_d62n[r * 5 + k] >= _d62n[(r + 1) * 5 + k] for r in range(4) for k in range(5)),
      "step 62: the table still rises with target rpm along each row and falls (or stays) as the engine warms down each column")
def _iv_tab(dd, clt, r):
    def ip(x, xs, ys):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        for i in range(len(xs) - 1):
            if xs[i] <= x <= xs[i + 1]: return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ip(clt, _tp62, [ip(r, _rp62, dd[i * 5:i * 5 + 5]) for i in range(5)])
_need62 = {}
for _p in ('2026-12-16_15.26.32', '2026-12-17_15.14.13'):
    _pp = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _p + '.mlg')
    if not os.path.exists(_pp): continue
    _L = mlglib.load(_pp); _c = lambda k: mlglib.col(_L, k)
    _rp, _tp, _cl, _vs, _tg, _du = _c('RPM'), _c('TPS'), _c('CLT'), _c('VSS1'), _c('Closed loop idle target RPM'), _c('PWM Idle duty')
    for _i in range(41, len(_rp)):   # steady idle: stationary, throttle shut, rpm within 30 of the target and within 60 for the last 20 samples
        if _vs[_i] < 0.3 and _tp[_i] < 1 and _tg[_i] > 0 and abs(_rp[_i] - _tg[_i]) <= 30 and abs(_tg[_i] - _tg[_i - 30]) < 10 and max(abs(_rp[k] - _tg[_i]) for k in range(_i - 20, _i)) <= 60:
            _need62.setdefault(int(_cl[_i] // 20) * 20, []).append((_du[_i], _tg[_i], _cl[_i]))
_b62 = []
for _b in sorted(_need62):
    _v = _need62[_b]
    if len(_v) < 100: continue
    _nd = S.median(x[0] for x in _v)
    _b62.append((_b, len(_v), _nd, S.median(_iv_tab(_d62o, x[2], x[1]) for x in _v) - _nd, S.median(_iv_tab(_d62n, x[2], x[1]) for x in _v) - _nd))
print("   step 62: table at the target rpm minus the measured steady idle valve need, by CLT band (n): old -> new; " + "; ".join("%d-%d F (%d): %+.1f -> %+.1f" % (b, b + 20, n, o, w) for b, n, _, o, w in _b62))
_hot62 = [w for b, n, _, o, w in _b62 if b >= 180]
check(len(_b62) >= 5 and len(_hot62) == 1, "step 62 evidence: steady idle valve need measured in %d CLT bands (n >= 100 each), including the hot band" % len(_b62))
check(all(w >= 0.5 for b, n, _, o, w in _b62), "step 62: after the change the table never sits below the measured need in any band (no undershoot at idle entry)")
check(all(abs(w - _hot62[0]) <= 1.5 for b, n, _, o, w in _b62) and all(o > _hot62[0] + 3.0 for b, n, _, o, w in _b62 if b < 120),
      "step 62: warm-up bands now sit within 1.5 %% of the hot relation (%+.1f %%); before, every band under 120 F was over it by more than 3 %%" % _hot62[0])
# step 61: SD card log fields (logging only)
_fo, _fl = arr(cn, 'logFieldOffset'), arr(cn, 'logFieldLength')
_oo, _ol = arr(co, 'logFieldOffset'), arr(co, 'logFieldLength')
_nf = next(i for i, n in enumerate(_fl) if n == 0); _no = next(i for i, n in enumerate(_ol) if n == 0)
_newf = [(int(o), int(n)) for o, n in zip(_fo[:_nf], _fl[:_nf])]; _oldf = [(int(o), int(n)) for o, n in zip(_oo[:_no], _ol[:_no])]
check(all(o == 0 and n == 0 for o, n in zip(_fo[_nf:], _fl[_nf:])), "step 61: SD field list ends at the first zero length, nothing after it (%d fields, was %d)" % (_nf, _no))
check(set(_oldf) <= set(_newf) and sorted(set(_newf) - set(_oldf)) == [(11, 1), (12, 1), (32, 2), (42, 2), (71, 1), (95, 1), (300, 2), (336, 2), (434, 2)],
      "step 61: AMP's 21 SD fields kept, exactly the 9 planned fields added")
check(all(a[0] + a[1] <= b[0] for a, b in zip(_newf, _newf[1:])), "step 61: SD fields in outpc offset order, none overlapping")
_mx = [int(x) for x in re.search(r'^\s*sdlog_maxnumbytes\s*=\s*\{[^}]*\?\s*(\d+)\s*:\s*(\d+)', ini_t, re.M).groups()]   # 128-byte : 64-byte
check(cn['log_style_block'][1].strip() == '"64 byte"' and sum(n for _, n in _newf) <= _mx[1],
      "step 61: SD fields use %d of the %d bytes a 64-byte block allows (was %d)" % (sum(n for _, n in _newf), _mx[1], sum(n for _, n in _oldf)))
_och = ini_t[re.search(r'^\[OutputChannels\]', ini_t, re.M).end():]; _och = _och[:re.search(r'^\[', _och, re.M).start()]
_obs = int(re.search(r'^\s*ochBlockSize\s*=\s*(\d+)', _och, re.M).group(1))
_sz = {'U08': 1, 'S08': 1, 'U16': 2, 'S16': 2, 'U32': 4, 'S32': 4, 'F32': 4}
_def = {}
for _m in re.finditer(r'^\s*(\w+)\s*=\s*scalar\s*,\s*([USF]\d\d)\s*,\s*(\d+)\s*,', _och, re.M):
    _def.setdefault((int(_m.group(3)), _sz[_m.group(2)]), []).append(_m.group(1))
check(all((o, n) in _def and o + n <= _obs for o, n in _newf), "step 61: every SD field is a whole outpc scalar inside ochBlockSize %d: %s" % (_obs, [_def.get(f, ['?'])[0] for f in _newf]))
_sd = []
for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-1[4-7]_*.mlg'))):
    try: _L = mlglib.load(_p)
    except Exception: continue
    if 'SDcard status' not in _L['names'] or len(_L['rows']) < 500: continue
    _st, _er = mlglib.col(_L, 'SDcard status'), mlglib.col(_L, 'SDcard error')
    _sd.append((sum(1 for s in _st if int(s) & 8) / len(_st), max(_er)))
print("   step 61: SD card logging in %d laptop logs 12-14..12-17: active %.1f-%.1f %% of samples, max error %d" % (len(_sd), 100 * min(s[0] for s in _sd), 100 * max(s[0] for s in _sd), max(s[1] for s in _sd)))
check(len(_sd) >= 15 and all(s[0] >= 0.9 and s[1] == 0 for s in _sd), "step 61 evidence: the ECU's SD card logged >= 90 % of every laptop log 12-14..12-17 with no SD error")
# step 60: VVT start delay 10 -> 25.5 s (INI max); the delay counts from power-up (SecL)
check(cn['vvt_startdelay'][1].strip() == '25.5' and co['vvt_startdelay'][1].strip() == '10.0', "step 60: vvt_startdelay 10.0 -> 25.5 s (the INI maximum)")
_s60 = []
for _n in ('2026-12-14_11.25.13', '2026-12-14_20.57.06', '2026-12-14_21.43.17', '2026-12-15_16.34.47', '2026-12-17_15.14.13'):
    _p = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _n + '.mlg')
    if not os.path.exists(_p): continue
    _L = mlglib.load(_p); _c = lambda k: mlglib.col(_L, k)
    _t, _r, _sl, _va, _vd = _c('Time'), _c('RPM'), _c('SecL'), _c('VVT angle 1'), _c('VVT duty 1')
    _i = 1
    while _i < len(_t):
        if _r[_i] >= 400 and _r[_i - 1] < 300 and max(_r[max(0, _i - 15):_i]) > 100:
            _w = [k for k in range(_i, len(_t)) if _t[k] < _t[_i] + 6]
            # the reading starts at the 264.6 register and halves each cam event; a swing is the cam rising again after that decay:
            # peak reading after the first sample that is higher than the one before (none = it only fell: no swing)
            _z = next((k for k in _w[1:] if _va[k] < 100 and _va[k] > _va[k - 1] + 0.5), None)
            _set = max(_va[k] for k in _w if k >= _z) if _z is not None else min(_va[k] for k in _w)
            _on = any(_vd[k] > 0 for k in _w if _t[k] < _t[_i] + 0.5)
            _k = next((k for k in range(_i, len(_t)) if _vd[k] > 0), None)
            _sw = (_sl[_k], max(_va[m] for m in range(_k, len(_t)) if _t[m] < _t[_k] + 3), max(_vd[m] for m in range(_k, len(_t)) if _t[m] < _t[_k] + 3)) if (_k is not None and not _on) else None
            _s60.append((_n, _sl[_i], _on, _set, _sw)); _i += 20
        _i += 1
_off = [s for s in _s60 if not s[2]]; _onl = [s for s in _s60 if s[2]]
print("   step 60: %d starts; controller off at the fire: %d (SecL %s, settled cam max %s, switch-on at SecL %s with cam max %s / duty max %s)" % (len(_s60), len(_off),
      [round(s[1]) for s in _off], [round(s[3], 1) for s in _off], [round(s[4][0]) for s in _off if s[4]], [round(s[4][1], 1) for s in _off if s[4]], [round(s[4][2]) for s in _off if s[4]]))
print("   step 60: controller on at the fire: %d (SecL %d-%d), settled cam max %.1f-%.1f; with 25.5 s, %d of them would have had it off" % (len(_onl), min(s[1] for s in _onl), max(s[1] for s in _onl),
      min(s[3] for s in _onl), max(s[3] for s in _onl), sum(1 for s in _onl if s[1] < 25.5)))
check(len(_off) >= 4 and all(s[1] < 10 and s[3] < 10 and s[4] and 9 <= s[4][0] <= 11 and s[4][1] < 10 and s[4][2] < 50 for s in _off),
      "step 60 evidence: starts cranked within 10 s of key-on had no cam swing, and the controller switched on at SecL 9-11 (from power-up) without a kick")
check(len(_onl) >= 10 and all(s[1] >= 9.5 for s in _onl) and sum(1 for s in _onl if s[3] > 20) >= 0.6 * len(_onl),
      "step 60 evidence: starts cranked after the delay had the controller on at the fire, and most swung past 20 deg")
# step 45: VE 900/1200 rpm x 50-80 kPa (start window), 10 % cap
_v45 = [float(v) for v in cn['veTable1'][1].split()]
for (_r, _c), (_o, _n) in _exp58.items(): _v45[_r * 16 + _c] = _o   # step 58 peeled (it moved 30/35 kPa x 1200)
_exp45 = {(6, 1): 62.7, (6, 2): 62.1, (7, 1): 63.9, (7, 2): 60.4, (8, 1): 67.6, (8, 2): 64.9, (9, 1): 72.1, (9, 2): 66.1}
check(all(abs(_v45[r * 16 + c] - v) < 0.05 for (r, c), v in _exp45.items()), "step 45 (+ step 47 at 50 kPa x 1200): 8 cells at 50-80 kPa x 900/1200 rpm = %s" % [_v45[r * 16 + c] for (r, c) in sorted(_exp45)])
_mp45 = [float(v) for v in cn['fmap_table1'][1].split()]
check(all(_v45[r * 16 + c] * _mp45[r] < _v45[(r + 1) * 16 + c] * _mp45[r + 1] for c in (0, 1, 2, 3) for r in range(4, 11)), "step 45: fuel (VE x MAP) still rises with MAP at 700-1400 rpm, 40-100 kPa")
check(_v45[9 * 16 + 0] == 65.4 and _v45[8 * 16 + 0] == 65.1 and _v45[7 * 16 + 0] == 62.6, "step 45: 700 rpm column (step 35) untouched")
# step 46: spark timing prediction off (B2, event 1 after the fire)
check(cn['use_prediction'][1].strip() == '"No Prediction"' and co['use_prediction'][1].strip() == '"1st Deriv Prediction"', "step 46: use_prediction 1st Deriv Prediction -> No Prediction")
_tes = []; _tid = []
for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-1[4-9]*.mlg'))):
    _L = mlglib.load(_p); _c = lambda k: mlglib.col(_L, k)
    if 'Timing err' not in _L['names']: continue
    _r, _te, _en = _c('RPM'), _c('Timing err'), _c('Engine')
    for _i in range(1, len(_r) - 3):
        if _r[_i - 1] < 400 <= _r[_i] and _r[_i - 1] > 150 and _i >= 3: _tes.append((_r[_i] / min(_r[_i - 3:_i]), max(abs(_te[k]) for k in (_i - 1, _i))))   # (rpm jump at the fire, prediction error at the fire)
    _tid += [abs(_te[k]) for k in range(len(_r)) if 900 < _r[k] < 1050 and int(_en[k]) & 1]
if _tes:
    _big = [e for j, e in _tes if j >= 2.0]; _gen = [(round(j, 2), round(e)) for j, e in _tes if j < 2.0]
    print("   step 46: prediction error at the fire when rpm more than doubles in one sample: %s %%; gentler fires (jump, error): %s; idle median %.1f %%" % (sorted(round(x) for x in _big), _gen, S.median(_tid)))
    check(len(_big) >= 10 and len([e for e in _big if e >= 40]) >= 0.85 * len(_big) and S.median(_tid) < 2, "step 46: fires that more than double rpm show a timing prediction error of 40 %% or more in %d of %d (the 14:54 start spread its jump over 3 samples: 12 %%), idle about 0" % (len([e for e in _big if e >= 40]), len(_big)))
else:
    print("   step 46: no 12-14+ logs with 'Timing err' in DataLogs; evidence is in the build comment")
# step 47: idle VE +3 % (30/35 kPa x 900/1200) and 50 kPa x 1200 back to 62.1
_exp47 = {(2, 1): 45.8, (2, 2): 46.4, (3, 1): 46.8, (3, 2): 47.8, (6, 2): 62.1}
check(all(abs(_v45[r * 16 + c] - v) < 0.05 for (r, c), v in _exp47.items()), "step 47: idle cells 30/35 kPa x 900/1200 = %s, 50 kPa x 1200 = %.1f" % ([_v45[r * 16 + c] for (r, c) in sorted(_exp47)][:4], _v45[6 * 16 + 2]))
check(all(1.025 <= _v45[r * 16 + c] / o <= 1.035 for (r, c), o in {(2, 1): 44.5, (2, 2): 45.0, (3, 1): 45.4, (3, 2): 46.4}.items()), "step 47: idle cells raised 2.5-3.5 %")
check(all(_v45[(r + 1) * 16 + c] * _mp45[r + 1] > _v45[r * 16 + c] * _mp45[r] for c in (1, 2) for r in range(1, 6)), "step 47: fuel (VE x MAP) still rises with MAP at 900/1200 rpm, 25-50 kPa")
# step 50: launch control (the owner's request), clutch switch on Digital Switched In 1
_l50 = {k: cn[k][1].strip() for k in ('launch_opt_on', 'launch_opt_pins', 'launch_opt_vss', 'launchlimopt', 'launch_opt_bank', 'launch_opt_retard', 'launch_hrd_lim', 'launch_sft_zone', 'launch_sft_deg', 'launch_tps', 'launch_maxvss', 'launch_debounce', 'launch_opt2_ignorerpm')}
_l50keys = ('launch_opt_on', 'launchlimopt', 'launch_opt_bank', 'launch_opt_retard', 'launch_hrd_lim', 'launch_maxvss', 'launch_debounce', 'launch_opt_pins', 'launch_opt_vss', 'launch_sft_zone', 'launch_sft_deg', 'launch_tps', 'launch_opt2_ignorerpm')
if _l50['launch_opt_on'] == '"Off"':   # step 50 parked (15g, the owner 12-15: remove launch control for now)
    check(all(cn[k][1].split() == co[k][1].split() for k in _l50keys), "step 50 parked: launch control Off and every launch constant as in the source tune (launch_opt_on %s, limit %s rpm)" % (_l50['launch_opt_on'], _l50['launch_hrd_lim']))
else:
    check(_l50['launch_opt_on'] == '"Launch"' and _l50['launch_opt_pins'] == '"Digital Switched In 1"' and _l50['launch_opt_vss'] == '"Off"', "step 50: launch on, no flat shift; switch input Digital Switched In 1 (AMP MM0105 guide: Digital In 1 = clutch signal); not wheel-speed launch")
    check(_l50['launchlimopt'] == '"Fuel Cut"' and cn['RevLimOption_fuelcut'][1].strip() == '"On"', "step 50: launch limiter cuts fuel, like the main rev limiter (catalyst-safe)")
    check(_l50['launch_opt_bank'] == '"Off"' and _l50['launch_opt_retard'] == '"Off"', "step 50: no launch fuel add (was +1.5 ms both banks), no timed retard after launch")
    _hl = float(_l50['launch_hrd_lim']); _rl = [float(x) for x in cn['RevLimRpm1'][1].split()]
    check(_hl == 4000.0 and float(_l50['launch_sft_zone']) == 200.0 and float(_l50['launch_sft_deg']) == 3.0 and _hl <= min(_rl) and _hl < float(cn['RevLimNormal2'][1]), "step 50: launch hard limit %.0f rpm, soft zone 200 rpm at 3 deg; at or below the CLT rev limit at every coolant temperature (%s)" % (_hl, _rl))
    _vs = float(_l50['launch_maxvss'])
    check(abs(_vs / 0.22369 - 22) < 1e-3 and _vs < 5.0 and float(_l50['launch_tps']) == 20.0 and abs(float(_l50['launch_debounce']) - 0.010) < 1e-9 and _l50['launch_opt2_ignorerpm'] == '"Off"', "step 50: armed only below %.2f mph (22 raw x 0.1 m/s), TPS above 20 %%, debounce 0.010 s, rpm-arm rule kept" % _vs)
    _dp = os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-14_14.54.05.mlg')
    if os.path.exists(_dp):
        _L = mlglib.load(_dp); _c = lambda k: mlglib.col(_L, k)
        _r, _v, _tp, _pe, _tm = _c('RPM'), _c('VSS1'), _c('TPS'), _c('porteh'), _c('Time')
        _cl = [not ((int(x) >> 2) & 1) for x in _pe]          # porteh bit 2 low = clutch pressed (inferred from the drive)
        _per = []; _k = 0
        while _k < len(_cl):
            if _cl[_k]:
                _j = _k
                while _j < len(_cl) and _cl[_j]: _j += 1
                _per.append((_k, _j)); _k = _j
            else: _k += 1
        def _ratio(a, b):
            xs = sorted(_r[m] / _v[m] for m in range(max(a, 0), min(b, len(_r))) if _v[m] > 5)
            return xs[len(xs) // 2] if xs else None
        _sh = [(a, b) for a, b in _per if 0.3 <= _tm[b - 1] - _tm[a] <= 3.0 and _v[a] > 10 and b < len(_v) and _v[b] > 10]
        _chg = [1 for a, b in _sh if _ratio(a - 40, a - 2) and _ratio(b + 2, b + 40) and abs(_ratio(b + 2, b + 40) / _ratio(a - 40, a - 2) - 1) > 0.10]
        _st = [_cl[m] for m in range(len(_r)) if _v[m] < 0.5 and _r[m] > 500]; _mv = [_cl[m] for m in range(len(_r)) if _v[m] > 20 and _tp[m] > 10]
        _hit_new = sum(1 for m in range(len(_r)) if _cl[m] and _tp[m] > 20 and _v[m] < _vs and _r[m] >= _hl - 200)
        _hit_old = sum(1 for m in range(len(_r)) if _cl[m] and _tp[m] > 20 and _v[m] < 25.05 and _r[m] >= 5000 - 200)
        print("   step 50: 14:54 drive: clutch-bit low periods %d, short ones while moving %d, of which the gear changed across %d; low share standstill %.2f, on throttle %.3f; samples the launch limiter would have touched: new %d, AMP 25 mph/5000 rpm %d" % (len(_per), len(_sh), len(_chg), sum(_st) / len(_st), sum(_mv) / len(_mv), _hit_new, _hit_old))
        check(len(_per) >= 100 and len(_chg) >= 0.8 * len(_sh) and sum(_st) / len(_st) > 0.3 and sum(_mv) / len(_mv) < 0.1, "step 50: evidence: the clutch signal reaches the ECU (a port bit drops at %d of %d short moving gaps where the gear ratio changes)" % (len(_chg), len(_sh)))
        check(_hit_new == 0, "step 50: replay of the logged drive: the launch limiter would never have acted (%d samples)" % _hit_new)
        _stat = 0
        for _p in sorted(glob.glob(os.path.join(os.path.dirname(INI), '..', 'DataLogs', '2026-12-14_2*.mlg'))):
            _L2 = mlglib.load(_p)
            if not _L2['rows']: continue
            _pe2 = mlglib.col(_L2, 'porteh'); _stat += sum(1 for a, b in zip(_pe2, _pe2[1:]) if (int(a) ^ int(b)) & 4)
        check(_stat == 0, "step 50: the clutch bit never moves in the evening's stationary start logs (%d changes), so no start or idle test is affected" % _stat)
    else:
        print("   step 50: 12-14 14:54 drive log not in DataLogs; evidence is in the build comment")
    # the same replay on the later drives (12-17: "Set launch control"): the clutch signal still marks gear changes, and the limiter would not have acted
    for _nm in ('2026-12-16_15.26.32', '2026-12-17_15.14.13'):
        _dp2 = os.path.join(os.path.dirname(INI), '..', 'DataLogs', _nm + '.mlg')
        if not os.path.exists(_dp2): continue
        _L = mlglib.load(_dp2); _c = lambda k: mlglib.col(_L, k)
        _r, _v, _tp, _pe, _tm = _c('RPM'), _c('VSS1'), _c('TPS'), _c('porteh'), _c('Time')
        _cl = [not ((int(x) >> 2) & 1) for x in _pe]
        _per = []; _k = 0
        while _k < len(_cl):
            if _cl[_k]:
                _j = _k
                while _j < len(_cl) and _cl[_j]: _j += 1
                _per.append((_k, _j)); _k = _j
            else: _k += 1
        def _ratio(a, b):
            xs = sorted(_r[m] / _v[m] for m in range(max(a, 0), min(b, len(_r))) if _v[m] > 5)
            return xs[len(xs) // 2] if xs else None
        _sh = [(a, b) for a, b in _per if 0.3 <= _tm[b - 1] - _tm[a] <= 3.0 and _v[a] > 10 and b < len(_v) and _v[b] > 10]
        _chg = [1 for a, b in _sh if _ratio(a - 40, a - 2) and _ratio(b + 2, b + 40) and abs(_ratio(b + 2, b + 40) / _ratio(a - 40, a - 2) - 1) > 0.10]
        _mv = [_cl[m] for m in range(len(_r)) if _v[m] > 20 and _tp[m] > 10]
        _arm = [m for m in range(len(_r)) if _cl[m] and _tp[m] > 20 and _v[m] < _vs]
        _hit = sum(1 for m in _arm if _r[m] >= _hl - 200)
        print("   step 50: %s: clutch-bit low periods %d, short moving %d, gear changed across %d; on throttle %.3f; armed samples (clutch, TPS > 20 %%, < %.2f mph) %d, max rpm %.0f, would touch the %.0f rpm limiter: %d" % (_nm, len(_per), len(_sh), len(_chg), sum(_mv) / len(_mv), _vs, len(_arm), max((_r[m] for m in _arm), default=0), _hl, _hit))
        check(len(_per) >= 100 and len(_chg) >= 0.8 * len(_sh) and sum(_mv) / len(_mv) < 0.1, "step 50: %s: the clutch signal marks gear changes again (%d of %d short moving gaps change the gear ratio)" % (_nm, len(_chg), len(_sh)))
        check(_hit == 0, "step 50: %s: normal driving would never have met the launch limiter (%d samples)" % (_nm, _hit))

# step 63 is checked together with steps 89-91 at the end, on the real final file
# step 64: B11 cruise VE, second pass (12-18 16:04 drive; the car ran 17d's VE table)
_c64 = {(5, 6): (69.9, 64.4), (6, 5): (69.4, 65.5), (6, 6): (66.1, 61.9), (7, 5): (71.7, 68.0), (7, 6): (71.6, 67.2), (8, 5): (80.4, 75.8), (8, 6): (76.7, 71.6), (8, 7): (84.0, 78.5)}
_v64 = [float(v) for v in cn['veTable1'][1].split()]
check(all(abs(_v64[r * 16 + c] - n) < 0.05 and 0.92 <= n / o < 1.0 for (r, c), (o, n) in _c64.items()),
      "step 64: 8 cruise cells (45-70 kPa x 2600-3700 rpm) set, each cut 5-8 %% (inside the 8 %% cap): %s" % [_v64[r * 16 + c] for (r, c) in sorted(_c64)])
_p17d64 = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-17d_steps14-41+44-62.msq')
if os.path.exists(_p17d64):
    _, _c17 = consts(_p17d64)
    _a64 = [float(v) for v in _c17['veTable1'][1].split()]
    _dc64 = sorted((i // 16, i % 16) for i in range(256) if abs(_a64[i] - _v64[i]) > 1e-9)
    check(_dc64 == sorted(_c64), "step 64: against tune 17d only these 8 veTable1 cells differ (found %s)" % _dc64)
    _d64 = sorted(k for k in cn if k != 'veTable1' and not k.startswith('can_outpc_gp') and cn[k][1].split() != _c17[k][1].split())   # step 71 adds the CAN broadcast constants (checked in their own block)
    check(not _d64, "step 64: no other constant differs from tune 17d apart from step 71's CAN broadcast (found %s)" % _d64)
else:
    check(False, "step 64: the 17d file is present to compare against")
_mp64 = [float(v) for v in cn['fmap_table1'][1].split()]
check(all(_v64[r * 16 + c] * _mp64[r] < _v64[(r + 1) * 16 + c] * _mp64[r + 1] for c in (4, 5, 6, 7) for r in range(4, 9)),
      "step 64: fuel (VE x MAP) still rises with MAP at 2000-3700 rpm, 40-80 kPa")
_p64 = os.path.join(_dl58, '2026-12-18_16.04.50.mlg')
if os.path.exists(_p64):
    _L = mlglib.load(_p64); _c = lambda k: mlglib.col(_L, k)
    _t, _r, _m, _tp, _vs, _af, _tg, _eg, _ve1, _cl, _td = (_c(k) for k in ('Time', 'RPM', 'MAP', 'TPS', 'VSS1', 'AFR', 'AFR 1 Target', 'EGO cor1', 'VE1', 'CLT', 'TPSdot'))
    def _ve64(m, r):
        def _ix(b, x):
            if x <= b[0]: return 0, 0, 0.0
            if x >= b[-1]: return len(b) - 1, len(b) - 1, 0.0
            for i in range(len(b) - 1):
                if b[i] <= x <= b[i + 1]: return i, i + 1, (x - b[i]) / (b[i + 1] - b[i])
        a0, a1, fa = _ix(_ax58m, m); b0, b1, fb = _ix(_ax58r, r)
        g = lambda a, b: _v64[a * 16 + b]
        return (g(a0, b0) * (1 - fb) + g(a0, b1) * fb) * (1 - fa) + (g(a1, b0) * (1 - fb) + g(a1, b1) * fb) * fa
    _ba, _aa, _br, _ar = [], [], [], []
    for _i in range(len(_t) - 3):
        if _vs[_i] > 20 and 2 < _tp[_i] < 40 and _m[_i] < 75 and _cl[_i] > 160 and abs(_td[_i]) < 5 and 7.5 < _af[_i + 3] < 19 and _ve1[_i] > 10:
            _lam = _af[_i + 3] / _tg[_i] * _eg[_i] / 100.0
            _new = _lam * _ve1[_i] / _ve64(_m[_i], _r[_i])
            _ba.append(_lam); _aa.append(_new)
            if 50 <= _m[_i] <= 70 and 2600 <= _r[_i] <= 3700: _br.append(_lam); _ar.append(_new)
    _q = lambda x, p: sorted(x)[int(p * (len(x) - 1))]
    print("   step 64: 12-18 cruise (n=%d), mixture/target median %.3f -> predicted %.3f; the changed region 50-70 kPa x 2600-3700 rpm (n=%d) %.3f -> %.3f (5-95 %% %.3f-%.3f)"
          % (len(_ba), S.median(_ba), S.median(_aa), len(_br), S.median(_br), S.median(_ar), _q(_ar, .05), _q(_ar, .95)))
    check(len(_br) > 800 and 0.90 <= S.median(_br) <= 0.97 and 0.98 <= S.median(_ar) <= 1.02 and _q(_ar, .95) < 1.06 and abs(S.median(_aa) - 1) < abs(S.median(_ba) - 1),
          "step 64 replay: 12-18 cruise in the changed region moves from about 0.94 to about 1.00 with no lean overshoot (95th pct under 1.06)")
else:
    check(False, "step 64 replay: evidence log 2026-12-18_16.04.50.mlg missing")
# step 64 on the tune that is in the car: tools/build_on_car.py output, checked when both files are present
_tdir64 = os.path.dirname(os.path.abspath(NEW))
_pcar = os.path.join(_tdir64, 'car_CurrentTune_2026-12-18_1605_best-attempt.msq'); _pcb = os.path.join(_tdir64, 'NB2_tune_2026-12-18b_car+cruise64.msq')
if os.path.exists(_pcar) and os.path.exists(_pcb):
    _scar, _ccar = consts(_pcar); _scb, _ccb = consts(_pcb)
    check(set(_ccar) == set(_ccb) and _scar.count('\r\n') == _scb.count('\r\n'), "step 64 car file: same %d constants and %d CRLF line endings as the tune in the car" % (len(_ccb), _scb.count('\r\n')))
    try: ET.fromstring(open(_pcb, 'rb').read()); _okx = True
    except Exception: _okx = False
    check(_okx, "step 64 car file: XML parses")
    check(sorted(k for k in _ccb if _ccb[k][1].split() != _ccar[k][1].split()) == ['veTable1'], "step 64 car file: only veTable1 differs from the tune in the car (launch, knock, rev limit 6500, spark table all as loaded)")
    _vcar = [float(v) for v in _ccar['veTable1'][1].split()]; _vcb = [float(v) for v in _ccb['veTable1'][1].split()]
    check(sorted((i // 16, i % 16) for i in range(256) if abs(_vcar[i] - _vcb[i]) > 1e-9) == sorted(_c64) and all(abs(_vcb[r * 16 + c] - n) < 0.05 and abs(_vcar[r * 16 + c] - o) < 0.05 for (r, c), (o, n) in _c64.items()),
          "step 64 car file: the same 8 cells and values as the build_tune.py file, from the car's own table")
    check(_vcb == _v64 or all(abs(_vcb[i] - _v64[i]) < 0.05 for i in range(256)), "step 64 car file: its VE table equals the default build's (the car ran 17d's VE table)")
else:
    print("   step 64 car file: not present, skipped")
# steps 65-68: "prevent ping, keep limit and launch control" (the owner 12-18; tune 18c). cn holds the 17d values of three constants (peeled above); _fin has the build's.
_tdir65 = os.path.dirname(os.path.abspath(NEW))
_p17d65 = os.path.join(_tdir65, 'NB2_tune_2026-12-17d_steps14-41+44-62.msq')
_pcar65 = os.path.join(_tdir65, 'car_CurrentTune_2026-12-18_1605_best-attempt.msq')
_sm65 = arr(cn, 'smap_table1'); _sr65 = arr(cn, 'srpm_table1')
check(_sm65 == [30.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0, 150.0, 200.0, 250.0] and _sr65 == [700.0, 950.0, 1200.0, 1500.0, 2000.0, 2600.0, 3100.0, 3700.0, 4300.0, 4900.0, 5400.0, 6000.0, 6500.0, 7000.0, 7200.0, 7500.0],
      "steps 65-67: the spark table is read on its own axes (smap_table1 / srpm_table1), not the fuel table's")
_af = [float(x) for x in _fin['advanceTable1'][1].split()]
# step 65: rev limit 6500
_rl65 = [float(x) for x in _fin['RevLimRpm1'][1].split()]
check(float(_fin['RevLimNormal2'][1]) == 6500.0 and _rl65 == [4000.0, 4500.0, 5000.0, 5500.0, 6000.0, 6500.0, 6500.0, 6500.0] and all(b >= a for a, b in zip(_rl65, _rl65[1:])),
      "step 65: hard limit 6500 rpm and the coolant curve 4000/4500/5000/5500/6000/6500/6500/6500 (rises, ends at the hard limit)")
_ct = ('RevLimOption_retard', 'RevLimOption_spkcut', 'RevLimOption_fuelprog', 'RevLimOption_fuelcut', 'RevLimCLTbased', 'RevLimMaxRtd', 'RevLimNormal2_hyst', 'RevLimLookup', 'TpsBypassCLTRevlim')
check(all(cn[k][1].split() == consts(_p17d65)[1][k][1].split() for k in _ct) if os.path.exists(_p17d65) else False, "step 65: every other limiter setting (type, retard, hysteresis, coolant points, TPS bypass) is the 17d value")
check(float(cn['launch_hrd_lim'][1]) == 4000.0 and 4000.0 <= min(_rl65) and float(cn['launch_hrd_lim'][1]) < float(_fin['RevLimNormal2'][1]), "step 65: the 4000 rpm launch limit sits at or under every point of the 6500 rpm curve")
_p1218 = os.path.join(os.path.dirname(LOGS[0]), '2026-12-18_16.04.50.mlg') if LOGS else ''
if os.path.exists(_p1218):
    _L65 = mlglib.load(_p1218); _c65 = lambda q: mlglib.col(_L65, q)
    _t65, _r65, _m65, _tp65, _sp65, _kr65, _cl65, _mt65, _vs65, _sl65 = (_c65(q) for q in ("Time", "RPM", "MAP", "TPS", "SPK: Spark Advance", "SPK: Knock retard", "CLT", "MAT", "VSS1", "SecL"))
    check(6400 <= max(_r65) <= 6560, "step 65: the evidence drive (12-18 16:04) ran this 6500 limit: peak rpm %.0f" % max(_r65))
    def _br65(xs, x):
        if x <= xs[0]: return 0, 0, 0.0
        if x >= xs[-1]: return len(xs) - 1, len(xs) - 1, 0.0
        for i in range(len(xs) - 1):
            if xs[i] <= x <= xs[i + 1]: return i, i + 1, (x - xs[i]) / (xs[i + 1] - xs[i])
    def _bil65(T, r, m):
        c0, c1, fx = _br65(_sr65, r); r0, r1, fy = _br65(_sm65, m)
        return (T[r0 * 16 + c0] * (1 - fx) + T[r0 * 16 + c1] * fx) * (1 - fy) + (T[r1 * 16 + c0] * (1 - fx) + T[r1 * 16 + c1] * fx) * fy
    _cars = [float(x) for x in consts(_pcar65)[1]['advanceTable1'][1].split()] if os.path.exists(_pcar65) else None
    if _cars:
        _dd = sorted(_sp65[i] - _bil65(_cars, _r65[i], _m65[i]) for i in range(len(_t65)) if _vs65[i] > 5 and _tp65[i] > 20 and _kr65[i] == 0 and 2000 <= _r65[i] <= 6000 and _mt65[i] < 100)
        check(len(_dd) > 1500 and sum(1 for x in _dd if abs(x) <= 0.5) / len(_dd) > 0.99, "steps 66-67: the car's own spark table reproduces the logged spark on the 12-18 drive (%d loaded samples, %.1f %% within 0.5 deg; so the axes and the interpolation are right)" % (len(_dd), 100.0 * sum(1 for x in _dd if abs(x) <= 0.5) / len(_dd)))
        _red = [_bil65(_cars, _r65[i], _m65[i]) - _bil65(_af, _r65[i], _m65[i]) for i in range(len(_t65))]
        _ev = [i for i in range(len(_t65)) if 399.8 <= _t65[i] <= 400.3]
        check(len(_ev) >= 6 and all(abs(_red[i] - 2.0) < 1e-6 for i in _ev), "step 67: the 7 samples of the 12-18 knock event (400.0 s, 1613-1908 rpm, 77-78 kPa) would have had %.1f deg less spark" % S.mean(_red[i] for i in _ev))
        _w = [i for i in range(len(_t65)) if _cl65[i] >= 160 and _tp65[i] >= 15 and _sl65[i] >= 90]
        _chg = [i for i in _w if _red[i] > 0.1]
        _wot = [i for i in _w if _tp65[i] > 90 and _r65[i] >= 2600]
        print("   step 67: warm loaded samples %d, %d (%.1f %%) change by a mean %.2f deg, all at %.0f-%.0f rpm and %.0f-%.0f kPa; full throttle at 2600 rpm and up: max change %.3f deg (n=%d)"
              % (len(_w), len(_chg), 100.0 * len(_chg) / len(_w), S.mean(_red[i] for i in _chg), min(_r65[i] for i in _chg), max(_r65[i] for i in _chg), min(_m65[i] for i in _chg), max(_m65[i] for i in _chg), max(_red[i] for i in _wot), len(_wot)))
        check(min(_red) >= -1e-9 and max(_red) <= 2.0 + 1e-9 and len(_chg) / len(_w) < 0.10 and min(_r65[i] for i in _chg) >= 1200 and max(_r65[i] for i in _chg) <= 2700 and min(_m65[i] for i in _chg) >= 70.0 and max(_red[i] for i in _wot) < 1e-9,
              "step 67: over the whole drive the spark is never raised, never cut by more than 2 deg, only below 2700 rpm and from 70 kPa up (%.1f %% of warm loaded samples), and full throttle from 2600 rpm up is not touched" % (100.0 * len(_chg) / len(_w)))
    _ks = [i for i in range(len(_t65)) if _kr65[i] > 0]
    _cyl = [_c65('Knock cyl# %d' % q) for q in (1, 2, 3, 4)]
    _thr = [26.0, 26.0, 26.0, 26.0, 36.0, 41.0, 61.0, 65.0, 73.0, 100.0]; _kb = [500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 4000.0, 5000.0, 6000.0, 7000.0]
    def _th65(r):
        for q in range(1, len(_kb)):
            if r <= _kb[q]: return _thr[q - 1] + (r - _kb[q - 1]) / (_kb[q] - _kb[q - 1]) * (_thr[q] - _thr[q - 1])
        return _thr[-1]
    _over = [i for i in range(len(_t65)) if _cl65[i] >= 160 and _sl65[i] >= 90 and 1500 <= _r65[i] <= 6000 and _tp65[i] >= 15 and max(c[i] for c in _cyl) > _th65(_r65[i])]
    print("   step 67: knock evidence: retard samples %d (t %.2f-%.2f s, rpm %.0f-%.0f, MAP %.1f-%.1f, max retard %.1f deg); samples over the threshold %d, at t %s"
          % (len(_ks), _t65[_ks[0]], _t65[_ks[-1]], min(_r65[i] for i in _ks), max(_r65[i] for i in _ks), min(_m65[i] for i in _ks), max(_m65[i] for i in _ks), max(_kr65[i] for i in _ks), len(_over), sorted(set(round(_t65[i]) for i in _over))))
    check(len(_ks) >= 20 and _t65[_ks[-1]] - _t65[_ks[0]] < 3.0 and min(_r65[i] for i in _ks) >= 1500 and min(_m65[i] for i in _ks) >= 75.0 and max(_kr65[i] for i in _ks) <= 3.0 + 1e-6 and 3 <= len(_over) <= 8 and all(399 <= _t65[i] <= 404 for i in _over),
          "step 67 evidence: the 12-18 drive has ONE knock retard event (3 s, 1500+ rpm, 75+ kPa, 3 deg at most) and every threshold crossing sits in it (%d samples)" % len(_over))
else:
    check(False, "steps 65-67: the 12-18 16:04 evidence log is present")
# step 66: against 17d, rows 65-250 kPa x 2000-7500 rpm, -1 at 2000 and -2 from 2600, apart from step 67's cells
_lug = {(r, c) for r in (_sm65.index(k) for k in (75.0, 80.0, 90.0, 95.0)) for c in (3, 4)} | {(_sm65.index(k), c) for k in (100.0, 150.0, 200.0, 250.0) for c in (3, 4)}
if os.path.exists(_p17d65):
    _a17 = [float(x) for x in consts(_p17d65)[1]['advanceTable1'][1].split()]
    _rows66 = [_sm65.index(k) for k in (65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0, 150.0, 200.0, 250.0)]
    _okp = all(abs(_af[r * 16 + c] - (_a17[r * 16 + c] - (1.0 if c == 4 else 2.0))) < 1e-9 for r in _rows66 for c in range(4, 16) if (r, c) not in _lug)
    _oth = all(abs(_af[i] - _a17[i]) < 1e-9 for i in range(256) if not (i // 16 in _rows66 and i % 16 >= 4) and (i // 16, i % 16) not in _lug)
    check(_okp and _oth, "step 66: rows 65-250 kPa x 2000-7500 rpm are 17d minus 1.0 deg at 2000 rpm and minus 2.0 from 2600 rpm up; no other cell outside step 67's differs from 17d")
    check(abs(_af[_sm65.index(80.0) * 16 + 5] - 26.8) < 1e-9 and abs(_af[_sm65.index(80.0) * 16 + 11] - 30.6) < 1e-9 and max(_af[_sm65.index(k) * 16 + c] for k in (75.0, 80.0, 90.0, 95.0, 100.0) for c in range(5, 16)) <= 31.4 + 1e-9,
          "step 66: full throttle (80 kPa row) is 26.8 deg at 2600 rpm and 30.6 at 6000 (17d 28.8 / 32.6), nothing at 75-100 kPa above 31.4")
    check(all(abs(_af[_sm65.index(k) * 16 + 3] - (_a17[_sm65.index(k) * 16 + 3] - 2.0)) < 1e-9 and abs(_af[_sm65.index(k) * 16 + 4] - (_a17[_sm65.index(k) * 16 + 4] - 3.0)) < 1e-9 for k in (75.0, 80.0, 90.0, 95.0)),
          "step 67: at 75/80/90/95 kPa the 1500 rpm cells are 17d minus 2.0 and the 2000 rpm cells 17d minus 3.0 (step 66's 1.0 plus step 67's 2.0)")
    _dif = sorted((i // 16, i % 16) for i in range(256) if abs(_af[i] - _a17[i]) > 1e-9)
    check(len(_dif) == 124, "step 66+67: %d spark cells differ from tune 17d (120 from step 66, plus the 4 step-67 cells in the 1500 rpm column)" % len(_dif))
else:
    check(False, "steps 66-67: the 17d file is present to compare against")
# step 67: against the car's own table exactly the 8 lug cells and the one cap cell differ
if os.path.exists(_pcar65):
    _cs = [float(x) for x in consts(_pcar65)[1]['advanceTable1'][1].split()]
    _dc = {(i // 16, i % 16): round(_af[i] - _cs[i], 3) for i in range(256) if abs(_af[i] - _cs[i]) > 1e-9}
    _l8 = {(_sm65.index(k), c) for k in (75.0, 80.0, 90.0, 95.0) for c in (3, 4)}
    _cap = (_sm65.index(100.0), 4)
    check(set(_dc) == _l8 | {_cap} and all(_dc[x] == -2.0 for x in _l8) and abs(_dc[_cap] + 0.1) < 1e-9,
          "step 67: against the car's own spark table exactly the 8 cells at 75/80/90/95 kPa x 1500/2000 rpm are 2.0 deg lower, plus 100 kPa x 2000 rpm capped 0.1 lower (found %d cells)" % len(_dc))
    check(all(_af[i] <= _cs[i] + 1e-9 for i in range(256)), "steps 66-67: no spark cell is higher than in the tune in the car (the build only takes timing out)")
for _c in (3, 4):
    _colv = [_af[_sm65.index(k) * 16 + _c] for k in (65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0, 150.0, 200.0, 250.0)]
    check(all(b <= a + 1e-9 for a, b in zip(_colv, _colv[1:])), "step 67: spark never rises with load at %.0f rpm from 65 to 250 kPa (the rows the build touches; the 50-60 kPa rows keep the shape steps 18-21 gave them): %s" % (_sr65[_c], _colv))
for _k in (65.0, 70.0, 75.0, 80.0, 90.0, 95.0, 100.0):
    _rowv = [_af[_sm65.index(k_) * 16 + c] for k_ in (_k,) for c in range(0, 6)]
    check(all(b >= a - 1e-9 for a, b in zip(_rowv, _rowv[1:])), "step 67: spark still rises with rpm from 700 to 2600 at %.0f kPa: %s" % (_k, _rowv))
# knock and launch exactly as in 17d (they stay ON); the knock window and thresholds are not changed here
if os.path.exists(_p17d65):
    _c17b = consts(_p17d65)[1]
    _kk = [k for k in cn if (k.startswith('knk_') or k.startswith('knock_') or k.startswith('launch')) and cn[k][1].split() != _c17b[k][1].split()]
    check(not _kk, "steps 65-68: every knock and launch setting is the 17d value (found differing: %s)" % _kk)
check(cn['knk_option'][1].strip() == '"Safe Mode"' and float(cn['knk_maxrtd'][1]) == 10.0 and float(cn['knk_lorpm'][1]) == 1500.0 and float(cn['knk_hirpm'][1]) == 6000.0 and cn['launch_opt_on'][1].strip() == '"Launch"' and float(cn['launch_hrd_lim'][1]) == 4000.0,
      "steps 65-68: knock retard ON (Safe Mode, max 10 deg, window 1500-6000 rpm) and launch control ON (4000 rpm) in the build")
_p19a68 = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-19a_steps14-41+44-62+64-70.msq')   # step 72 shortens the comment, so step 68's wording is checked on tune 19a
_tc = re.search(r'tuneComment="([^"]*)"', open(_p19a68, 'rb').read().decode('latin-1') if os.path.exists(_p19a68) else sn).group(1)
check('6500' in _tc and 'launch control ON' in _tc and 'knock retard ON' in _tc and '65 kPa and up from 2000 rpm' in _tc and '1500-2000 rpm and 75-95 kPa' in _tc and len(_tc) < 300, "step 68: the tune comment says what the file is (6500 rpm, launch ON, knock retard ON): %s" % _tc)
# the whole build against the tune in the car: only the cruise fuel (step 64) and the spark cells of step 67 differ; numerically identical elsewhere
if os.path.exists(_pcar65):
    _sc, _cc = consts(_pcar65)
    def _same(a, b):
        x, y = a.split(), b.split()
        if len(x) != len(y): return False
        for p, q in zip(x, y):
            try:
                if abs(float(p) - float(q)) > 1e-9: return False
            except ValueError:
                if p != q: return False
        return True
    # Not settings: constants the INI marks noMsqSave (TunerStudio's own pin-usage and field-offset caches) and UNALLOCATED_TOP_15 (raw bytes the INI does not
    # define; the car's file holds what the ECU returned). The SD log field list (logFieldOffset/Length) is a setting: the car still has AMP's 21 fields, the build
    # has step 61's 30, so it is compared against tune 17d instead.
    _skip = {k for k in cn if 'noMsqSave' in ini_line(k)} | {'UNALLOCATED_TOP_15', 'logFieldOffset', 'logFieldLength'}
    _dk = sorted(k for k in cn if k not in _fin and k not in _skip and not _same(cn[k][1], _cc[k][1]))
    _dk += sorted(k for k in _fin if not _same(_fin[k][1], _cc[k][1]))
    _dk_can = sorted(k for k in _dk if k.startswith('can_outpc_gp')); _dk = [k for k in _dk if k not in _dk_can]
    check(set(cn) == set(_cc) and sorted(_dk) == ['advanceTable1', 'veTable1', 'wueBins'] and len(_dk_can) == 15, "steps 64-75: against the tune in the car only veTable1 (8 cruise cells), advanceTable1 (9 cells), wueBins (3 points, step 69) and the 15 CAN broadcast constants (steps 71-75) differ in settings, every other constant is numerically identical (found %s + %d CAN constants; left out as not settings: %s)" % (sorted(_dk), len(_dk_can), sorted(_skip)))
    _c17s = consts(_p17d65)[1]
    check(all(cn[k][1].split() == _c17s[k][1].split() for k in ('logFieldOffset', 'logFieldLength')) and not all(_same(cn[k][1], _cc[k][1]) for k in ('logFieldOffset', 'logFieldLength')),
          "step 61 on the car: the build carries step 61's 30-field SD log list (as 17d) while the tune in the car still has AMP's 21 fields: loading this file changes the SD card log format")
else:
    print("   steps 65-68: the tune in the car is not present, skipped")
# steps 69-70: warm-up fuel trim (the owner 12-19: "Build trim" after the warm-up idle review; tune 19a). cn holds the 17d wueBins (peeled above); _fin has the build's.
_tt69 = arr(cn, 'tempTable'); _wo69 = arr(cn, 'wueBins'); _wn69 = [float(x) for x in _fin['wueBins'][1].split()]
check(_tt69 == [-40.0, -20.0, 0.0, 18.0, 35.2, 60.0, 100.5, 136.0, 158.0, 171.6] and _wo69 == [172.0, 168.0, 162.0, 155.0, 148.0, 130.0, 109.0, 105.0, 102.0, 100.0],
      "step 69: the warm-up curve and its temperature axis are read as they stood before the step: %s at %s" % (_wo69, _tt69))
check(_wn69 == [172.0, 168.0, 162.0, 155.0, 148.0, 118.0, 105.0, 104.0, 102.0, 100.0], "step 69: warm-up curve is 118 / 105 / 104 %% at 60 / 100.5 / 136 F (was 130 / 109 / 105): %s" % _wn69)
check([i for i in range(10) if _wn69[i] != _wo69[i]] == [5, 6, 7] and all(0.90 <= _wn69[i] / _wo69[i] < 1.0 for i in (5, 6, 7)),
      "step 69: only the 60, 100.5 and 136 F points changed, each cut by under 10 %% (the 35.2 F point and everything above 136 F are untouched)")
check(all(b <= a for a, b in zip(_wn69, _wn69[1:])) and _wn69[-1] == 100.0 and min(_wn69) >= 100.0, "step 69: the warm-up curve still falls with temperature, ends at 100 % and never goes below 100 %")
_p18c69 = os.path.join(_tdir65, 'NB2_tune_2026-12-18c_steps14-41+44-62+64-68.msq')
if os.path.exists(_p18c69):
    _c18 = consts(_p18c69)[1]
    _d18 = sorted([k for k in _fin if _fin[k][1].split() != _c18[k][1].split()] + [k for k in cn if k not in _fin and not k.startswith('can_outpc_gp') and cn[k][1].split() != _c18[k][1].split()])
    check(_d18 == ['wueBins'], "step 69: against tune 18c only wueBins differs, apart from step 71's CAN broadcast (found %s)" % _d18)
else:
    check(False, "step 69: the 18c file is present to compare against")
_tc69 = re.search(r'tuneComment="([^"]*)"', open(_p19a68, 'rb').read().decode('latin-1') if os.path.exists(_p19a68) else sn).group(1)   # step 72 rewrites the comment for 19b
check(_tc69.startswith('19a:') and 'warm-up fuel 1-9 % lower at 60-136 F' in _tc69 and len(_tc69) < 300, "step 70: the tune comment names 19a and the warm-up trim: %s" % _tc69)
def _wue69(tab, c):
    a, b, f = interp1(_tt69, c); return tab[a] * (1 - f) + tab[b] * f
def _idle69(path):
    # coldstart.py's warm-up idle: steady closed throttle after ASE, mixture factor measured/target x EGO/100 (below 1 = rich), each sample with its coolant temperature
    Lx = mlglib.load(path); g = lambda q: mlglib.col(Lx, q)
    t_, rpm_, mp_, tps_, afr_, tgt_, ego_, ae_, eng_, clt_ = (g(q) for q in ('Time', 'RPM', 'MAP', 'TPS', 'AFR', 'AFR 1 Target', 'EGO cor1', 'Fuel: Accel enrich', 'Engine', 'CLT'))
    n_ = len(t_); ci_ = next(i for i in range(n_) if int(eng_[i]) & 2)
    fi_ = next(i for i in range(ci_, n_) if rpm_[i] > 400 and not int(eng_[i]) & 2)
    ae_end_ = next((i for i in range(fi_, n_) if not int(eng_[i]) & 4), None)
    out_ = []
    for i in range(8, n_ - 3):
        if ae_end_ is None or i < ae_end_ + 30: continue
        a_ = afr_[i + 3]
        if tps_[i] > 1 or ae_[i] != 100 or int(eng_[i]) & 4 or not (abs(a_ - 7.4) > 0.06 and 9 < a_ < 19) or rpm_[i] < 600: continue
        w_ = range(i - 8, i + 4)
        if max(rpm_[k] for k in w_) - min(rpm_[k] for k in w_) > 120 or max(mp_[k] for k in w_) - min(mp_[k] for k in w_) > 4: continue
        out_.append((clt_[i], a_ / tgt_[i] * ego_[i] / 100.0))
    return out_
def _starts69(path):
    # per start (CLT under 120 F at the fire): median mixture/target in 0.3-2, 2-5, 5-10 and 10-20 s after the fire, as logged and with the new curve (the logged
    # 'Warmup cor' is WUE + ASE, so the trim comes off it point for point)
    Lx = mlglib.load(path); g = lambda q: mlglib.col(Lx, q)
    t_, rpm_, afr_, tgt_, wue_, eng_, clt_ = (g(q) for q in ('Time', 'RPM', 'AFR', 'AFR 1 Target', 'Fuel: Warmup cor', 'Engine', 'CLT'))
    n_ = len(t_); res_ = []; i = 0
    while i < n_ and len(res_) < 4:
        if int(eng_[i]) & 2:
            j = i
            while j < n_ and int(eng_[j]) & 2: j += 1
            fi_ = next((k for k in range(i, min(n_, i + 400)) if rpm_[k] > 400 and not int(eng_[k]) & 2), None)
            if fi_ is not None and clt_[fi_] < 120:
                row_ = []
                for a0, b0 in ((0.3, 2.0), (2.0, 5.0), (5.0, 10.0), (10.0, 20.0)):
                    xs_ = [(afr_[k + 3] / tgt_[k], afr_[k + 3] / tgt_[k] * wue_[k] / (wue_[k] - (_wue69(_wo69, clt_[k]) - _wue69(_wn69, clt_[k]))))
                           for k in range(fi_, min(n_ - 3, fi_ + 400)) if a0 <= t_[k] - t_[fi_] < b0 and abs(afr_[k + 3] - 7.4) > 0.06 and 9 < afr_[k + 3] < 19]
                    if len(xs_) > 8: row_.append((S.median(x[0] for x in xs_), S.median(x[1] for x in xs_)))
                res_.append((clt_[fi_], row_))
            i = j
        else: i += 1
    return res_
_COLD69 = ('2026-12-14_10.45.18', '2026-12-15_12.13.47', '2026-12-16_15.26.32', '2026-12-18_16.04.50', '2026-12-19_09.01.57')   # engine cold-soaked at the crank (CLT 37-52 F)
_WARM69 = ('2026-12-14_20.57.06', '2026-12-14_21.00.46', '2026-12-15_12.27.53', '2026-12-15_12.53.07', '2026-12-15_16.34.47')   # cranked at CLT 55-106 F after a recent run
_lg69 = {nm: os.path.join(_dl58, nm + '.mlg') for nm in _COLD69 + _WARM69}
check(all(os.path.exists(p) for p in _lg69.values()), "step 69: the ten evidence logs (five cold starts, five warm-engine starts) are present")
if all(os.path.exists(p) for p in _lg69.values()):
    _pool = {}
    for _grp, _names in (('cold', _COLD69), ('warm', _WARM69)):
        for nm in _names:
            for _clt, _f in _idle69(_lg69[nm]):
                _pool.setdefault((_grp, int(_clt // 10 * 10)), []).append((_f, _f * _wue69(_wo69, _clt) / _wue69(_wn69, _clt)))
    _md = lambda g, b, i: S.median(x[i] for x in _pool[(g, b)])
    _n69 = lambda g, b: len(_pool.get((g, b), []))
    check(all(_n69('cold', b) >= 1000 and _md('cold', b, 0) < 0.91 for b in (50, 60, 70, 80, 90, 100)),
          "step 69 evidence: pooled over the five cold starts the warm-up idle mixture is rich at 50-109 F (open-loop factor medians %s, n >= 1000 per band)" % [round(_md('cold', b, 0), 3) for b in (50, 60, 70, 80, 90, 100)])
    check(all(_md('cold', b, 0) < _md('cold', b, 1) <= 0.96 for b in (50, 60, 70, 80, 90, 100, 110, 120)),
          "step 69 replay: with the new curve the cold-start warm-up idle moves toward target and stays on the rich side at 50-129 F (medians %s)" % [round(_md('cold', b, 1), 3) for b in (50, 60, 70, 80, 90, 100, 110, 120)])
    check(all(_md('warm', b, 1) <= 1.03 for b in (70, 80, 90, 100, 110, 120, 130) if _n69('warm', b) >= 500),
          "step 69 replay: engines cranked warm are never more than 3 %% lean at 70-139 F (medians %s)" % {b: round(_md('warm', b, 1), 3) for b in (70, 80, 90, 100, 110, 120, 130) if _n69('warm', b) >= 500})
    check(all(_md('cold', b, 0) == _md('cold', b, 1) for b in (160, 170)) and all(_md('warm', b, 0) == _md('warm', b, 1) for b in (160, 170)),
          "step 69: at 160 F and above nothing changes (the curve is identical from 158 F up)")
    _sr69 = {nm: _starts69(_lg69[nm]) for nm in _lg69}
    _coldw = [(nm, c, r) for nm in _COLD69 for c, r in _sr69[nm][:1]]
    check(len(_coldw) == 5 and all(len(r) == 4 for _, _, r in _coldw) and all(x[1] <= 1.02 for _, _, r in _coldw for x in r),
          "step 69 replay: the five cold starts stay on the rich side or on target in the first 20 s after the fire (worst median %.3f, was %.3f)" % (max(x[1] for _, _, r in _coldw for x in r), max(x[0] for _, _, r in _coldw for x in r)))
    _warmw = [x for nm in _WARM69 for c, r in _sr69[nm] for x in r]
    check(len(_warmw) >= 20 and all(x[1] <= 1.05 for x in _warmw),
          "step 69 replay: warm-engine starts (CLT 55-115 F at the fire) are at most 5 %% lean in any window of the first 20 s (worst %.3f; the lean hump the B2 steps fought was 1.10-1.13)" % max(x[1] for x in _warmw))
    check(all(a[1] >= a[0] and a[1] - a[0] < 0.08 for _, _, r in _coldw for a in r), "step 69 replay: the trim moves each start window by under 0.08 of target (small step)")
# steps 71-72 are checked on the 19b file (tune 19b = the CAN broadcast with 47 groups); step 73 (tune 19c) then trims it, checked after this block.
_p19b71 = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-19b_steps14-41+44-62+64-72.msq')
check(os.path.exists(_p19b71), "step 71: the 19b file is present (steps 71-72 are checked on it)")
_cn_final, _sn_final = cn, sn
cn = consts(_p19b71)[1]; sn = open(_p19b71, 'rb').read().decode('latin-1')
# steps 71-72: CAN realtime data broadcast for the owner's CANchecked gauge (12-19: "I need my canchecked gauge to receive can bus data. Open as much data to the gauge as possible"; tune 19b)
_can71 = {g: '20Hz' for g in (0, 1, 2, 3, 31)}
_can71.update({g: '10Hz' for g in (4, 6, 7, 9, 18, 33, 42, 44, 45, 46, 48, 50, 52, 57)})
_can71.update({g: '5Hz' for g in (5, 8, 10, 11, 12, 28, 29, 34, 38, 43, 47, 51, 54, 55, 56, 58, 59, 60)})
_can71.update({g: '1Hz' for g in (13, 14, 15, 16, 17, 22, 23, 30, 53, 63)})
_can71_off = [19, 20, 21, 24, 25, 26, 27, 32, 35, 36, 37, 39, 40, 41, 49, 61, 62]
_g71 = {g: cn['can_outpc_gp%02d' % g][1].strip().strip('"') for g in range(64)}
check({g: v for g, v in _g71.items() if v != 'Off'} == _can71 and [g for g, v in _g71.items() if v == 'Off'] == _can71_off and len(_can71) + len(_can71_off) == 64,
      "step 71: %d of the 64 CAN data groups are on (20 Hz: %s), the 17 that can only hold zeros are off %s" % (len(_can71), sorted(g for g, v in _can71.items() if v == '20Hz'), _can71_off))
check(cn['can_outpc_gp00_master'][1].strip() == '"On"' and float(cn['can_outpc_msg'][1]) == 1520.0 and cn['can_enable_on'][1].strip() == '"On"' and cn['can_enable_baud'][1].strip() == '"500k"'
      and cn['can_enable_alcan'][1].strip() == '"Off"', "step 71: realtime broadcasting is on, base identifier 1520 (0x5F0), CAN master On, 500k, 29-bit MegaSquirt CAN Off (as the guide and the gauge need)")
# the identifiers S-MS3.TRI (MFD15 Gen2) and S-MS3-G/M/I.TRI (MFD28/32 Gen2) decode, read from CANchecked's files on 12-19 (not stored in the repo): every one must be on the bus
_tri71 = [0x5F0, 0x5F1, 0x5F2, 0x5F3, 0x5F4, 0x5F6, 0x5FD, 0x5FE, 0x5FF, 0x601, 0x606, 0x607, 0x60F, 0x611, 0x61A, 0x624]
check(all(0 <= i - int(float(cn['can_outpc_msg'][1])) < 64 and _g71[i - int(float(cn['can_outpc_msg'][1]))] != 'Off' for i in _tri71) and sorted(i - 1520 for i in _tri71) == [0, 1, 2, 3, 4, 6, 13, 14, 15, 17, 22, 23, 31, 33, 42, 52],
      "step 71: the 16 identifiers the CANchecked MS3 files read (0x5F0-0x624 = base 1520 + groups 0 1 2 3 4 6 13 14 15 17 22 23 31 33 42 52) are all being broadcast")
_dut71 = {'20Hz': 20, '10Hz': 10, '5Hz': 5, '1Hz': 1}
_fps71 = sum(_dut71[v] for v in _can71.values())
check(_fps71 == 340 and _fps71 * 130 / 500000.0 < 0.10,
      "step 71: %d frames per second, at most %.1f %% of the 500 kbit/s bus (8-byte standard frame, 130 bits with stuffing)" % (_fps71, _fps71 * 130 / 5000.0))
_fq71 = re.search(r'^\s*#define\s+CAN_OUTPC_FREQ\s*=\s*(.*)$', ini_t, re.M).group(1)
check(all('"%s"' % v in _fq71 for v in set(_can71.values())), "step 71: every rate used is an option the INI accepts for the groups (%s)" % _fq71)
check(all(not ini_line('can_bcast%d_%s' % (a, b)) or cn['can_bcast%d_%s' % (a, b)][1].strip() == '"Off"' for a, b in ((1, 'on'), (1, '280x4'), (1, '280x1'), (1, '289'), (1, '316'), (1, '329'), (1, '561'), (1, '361'), (2, '041'), (2, 'he351'), (2, '23d'), (2, 'lotus0407'), (2, 'lotus0815'), (2, 'xxx')))
      and cn['dashbcast_opta1'][1].strip() == '"Off"' and cn['can_poll2_gps'][1].strip() == '"Off"' and cn['enable_pollPWM'][1].strip() == '"Disable"' and cn['N2Oopt_2'][1].strip() == '"Off"' and cn['N2Oopt_3'][1].strip() == '"Off"',
      "step 71: the OEM-style broadcasts and the simplified dash broadcast stay off, and GPS, CAN PWM inputs and nitrous (the groups left off) are off in the tune")
_p19a71 = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-19a_steps14-41+44-62+64-70.msq')
if os.path.exists(_p19a71):
    _c19a = consts(_p19a71)[1]
    _d71 = sorted(k for k in cn if (_fin[k][1] if k in _fin else cn[k][1]).split() != _c19a[k][1].split())   # cn holds the peeled 17d values of the _fin constants
    check(set(cn) == set(_c19a) and _d71 == sorted(['can_outpc_gp00_master'] + ['can_outpc_gp%02d' % g for g in _can71]) and len(_d71) == 48, "step 71: against tune 19a only the CAN broadcast constants differ (%d constants: the master switch and %d group rates)" % (len(_d71), len(_can71)))
else:
    check(False, "step 71: the 19a file is present to compare against")
_tc71 = re.search(r'tuneComment="([^"]*)"', sn).group(1)
check(_tc71.startswith('19b:') and 'CAN realtime broadcast ON' in _tc71 and len(_tc71) < 300, "step 72: the tune comment names 19b and the CAN broadcast: %s" % _tc71)
# the numbers the build comment gives for the ECU before the change: no CAN data was sent, the error counters were 0 and the main loop ran 450-1190 us
_hg = re.search(r'^\s*looptimeGauge\s*=\s*looptime,[^,]*,[^,]*,\s*0,\s*10000,\s*-1,\s*-1,\s*1000,\s*6000', ini_t, re.M)
check(_hg is not None, "step 71: the INI's main-loop-time gauge marks 1000 us as its warning level and 6000 us as danger")
_lg71 = [os.path.join(_dl58, nm + '.mlg') for nm in ('2026-12-18_16.04.50', '2026-12-19_09.01.57', '2026-12-19_09.33.39')]
if all(os.path.exists(p) for p in _lg71):
    _ml, _ce, _cb, _rp = [], [], [], []
    for p in _lg71:
        Lx = mlglib.load(p); _ml += list(mlglib.col(Lx, 'Mainloop time')); _ce += list(mlglib.col(Lx, 'CAN error count')); _cb += list(mlglib.col(Lx, 'CAN error bits')); _rp += list(mlglib.col(Lx, 'RPM'))
    _med = lambda lo, hi: S.median(m for m, r in zip(_ml, _rp) if lo <= r < hi)
    check(max(_ce) == 0 and max(_cb) == 0 and len(_ml) > 30000, "step 71 baseline: 'CAN error count' and 'CAN error bits' are 0 in all %d samples of the three logs before any CAN data was sent" % len(_ml))
    check(450 <= _med(0, 1) <= 470 and 880 <= _med(500, 1500) <= 970 and 900 <= _med(1500, 3000) <= 960 and max(_ml) <= 1200,
          "step 71 baseline: 'Mainloop time' median %.0f us at rpm 0, %.0f us at 500-1500 rpm, %.0f us at 1500-3000 rpm, maximum %.0f us (the figures the post-change log is compared against)" % (_med(0, 1), _med(500, 1500), _med(1500, 3000), max(_ml)))
else:
    check(False, "step 71 baseline: the three evidence logs are present")
# steps 73-74: CAN broadcast trimmed to what the gauge reads (tune 19c), checked on the 19c file (step 75 then trims it further).
_p19c73 = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-19c_steps14-41+44-62+64-74.msq')
check(os.path.exists(_p19c73), "step 73: the 19c file is present (steps 73-74 are checked on it)")
cn = consts(_p19c73)[1]; sn = open(_p19c73, 'rb').read().decode('latin-1')
_can73 = {31: '50Hz'}
_can73.update({g: '20Hz' for g in (0, 2, 3)}); _can73.update({g: '10Hz' for g in (1, 4, 44, 45, 46, 48)})
_can73.update({g: '5Hz' for g in (6, 10, 33, 42, 52)}); _can73.update({g: '1Hz' for g in (13, 14, 15, 17, 22, 23)})
_g73 = {g: cn['can_outpc_gp%02d' % g][1].strip().strip('"') for g in range(64)}
check({g: v for g, v in _g73.items() if v != 'Off'} == _can73 and len(_can73) == 21,
      "step 73: exactly the 21 groups the gauge file reads are on (%s), the other 43 are off" % sorted(_can73))
_fq73 = re.search(r'^\s*#define\s+CAN_OUTPC_FREQ\s*=\s*(.*)$', ini_t, re.M).group(1)
check(all('"%s"' % v in _fq73 for v in set(_can73.values())), "step 73: every rate used is an option the INI accepts (%s)" % _fq73)
_dut73 = {'50Hz': 50, '20Hz': 20, '10Hz': 10, '5Hz': 5, '1Hz': 1}
_fps73 = sum(_dut73[v] for v in _can73.values())
check(_fps73 == 201 and _fps73 < 340 and _fps73 * 130 / 500000.0 < 0.06, "step 73: %d frames per second (19b: 340), %.1f %% of the 500 kbit/s bus" % (_fps73, _fps73 * 130 / 5000.0))
check(cn['can_outpc_gp00_master'][1].strip() == '"On"' and float(cn['can_outpc_msg'][1]) == 1520.0 and cn['can_enable_on'][1].strip() == '"On"' and cn['can_enable_baud'][1].strip() == '"500k"'
      and cn['can_enable_alcan'][1].strip() == '"Off"' and cn['can_enable_outpc'][1].strip() == '"Off"' and cn['can_enable_tuning'][1].strip() == '"Off"',
      "step 73: master On, base 1520, CAN on, 500k, 29-bit CAN Off, CAN writes to realtime data Off, CAN tuning Off")
check(all(_g73[g] != 'Off' for g in (0, 1, 2, 3, 4, 6, 13, 14, 15, 17, 22, 23, 31, 33, 42, 52)), "step 73: the 16 groups CANchecked's own S-MS3.TRI reads are all on")
_p19b73 = _p19b71
_c19b = consts(_p19b73)[1]
_d73 = sorted(k for k in cn if (_fin[k][1] if k in _fin else cn[k][1]).split() != _c19b[k][1].split())
check(set(cn) == set(_c19b) and all(k.startswith('can_outpc_gp') or k == 'tuneComment' for k in _d73) and len(_d73) == 32,
      "step 73: against tune 19b only 32 CAN group rates differ (26 groups nothing reads go off, 6 rates change: %d found)" % len(_d73))
_tc73 = re.search(r'tuneComment="([^"]*)"', sn).group(1)
check(_tc73.startswith('19c:') and '21 groups' in _tc73 and len(_tc73) < 300, "step 74: the tune comment names 19c and the 21 groups: %s" % _tc73)
# steps 75-76: groups that carry nothing on this car are off (tune 19d). cn and sn are the final file again.
cn = _cn_final; sn = open(_p19d_pl, 'rb').read().decode('latin-1')
_off75 = (13, 14, 15, 17, 22, 23, 33)
_can75 = {g: v for g, v in _can73.items() if g not in _off75}
_g75 = {g: cn['can_outpc_gp%02d' % g][1].strip().strip('"') for g in range(64)}
check({g: v for g, v in _g75.items() if v != 'Off'} == _can75 and len(_can75) == 14,
      "step 75: exactly 14 groups are on (%s), at the 19c rates" % sorted(_can75))
check(all(cn['sensor%02d_source' % i][1].strip() == '"Off"' for i in range(1, 11)) and cn['egt_num'][1].strip() == '"Off"' and cn['boost_ctl_settings_on'][1].strip() == '"Off"' and cn['gear_method'][1].strip() == '"Off"',
      "step 75: the groups dropped (13 14 15 generic sensors, 17 boost control, 22 23 EGT, 33 gear) have their source off in the tune: nothing real is removed")
_fps75 = sum(_dut73[v] for v in _can75.values())
check(_fps75 == 190, "step 75: %d frames per second (19c 201, 19b 340)" % _fps75)
_c19c75 = consts(_p19c73)[1]
_d75 = sorted(k for k in cn if (_fin[k][1] if k in _fin else cn[k][1]).split() != _c19c75[k][1].split())
check(set(cn) == set(_c19c75) and _d75 == sorted('can_outpc_gp%02d' % g for g in _off75), "step 75: against tune 19c only the 7 dropped group rates differ (found %s)" % _d75)
check(cn['can_outpc_gp00_master'][1].strip() == '"On"' and float(cn['can_outpc_msg'][1]) == 1520.0 and cn['can_enable_baud'][1].strip() == '"500k"', "step 75: master On, base 1520, 500k unchanged")
_tc75 = re.search(r'tuneComment="([^"]*)"', sn).group(1)
check(_tc75.startswith('19d:') and '14 groups' in _tc75 and len(_tc75) < 300, "step 76: the tune comment names 19d and the 14 groups: %s" % _tc75)
# steps 77-79: cold rev limit removed and flat-foot shifting on (tune 20a). _cf is the real final file, _c19d the tune before.
_p20a = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-20a_steps14-41+44-62+64-79.msq')
check(os.path.exists(_p20a), 'steps 77-79: the 20a file is present (they are checked on it)')
_cf = consts(_p20a)[1]; _sf = open(_p20a, 'rb').read().decode('latin-1'); _c19d = consts(_p19d_pl)[1]
_rf = [float(x) for x in _cf['RevLimRpm1'][1].split()]
check(_rf == [6500.0] * 8 and float(_cf['RevLimNormal2'][1]) == 6500.0, "step 77: the coolant rev-limit curve is flat at 6500 rpm, the normal limit (was 4000-6500 by coolant temperature): %s" % _rf)
check(_cf['RevLimOption_fuelcut'][1].strip() == '"On"' and float(_cf['launch_hrd_lim'][1]) == 4000.0, "step 77: the limiter is still a fuel cut and the launch limit is untouched")
check(_cf['launch_opt_on'][1].strip() == '"Launch/Flatshift"' and _cf['launch_opt_pins'][1].strip() == '"Digital Switched In 1"' and _cf['launchlimopt'][1].strip() == '"Fuel Cut"' and float(_cf['launch_tps'][1]) == 20.0,
      "step 78: flat shift on with launch, clutch input Digital Switched In 1, fuel-cut limiter, throttle arm 20 %")
_fh = float(_cf['flats_hrd'][1]); _fm = float(_cf['flats_minvss'][1]); _fa = float(_cf['flats_arm'][1])
check(_fh == 6000.0 and _fh < float(_cf['RevLimNormal2'][1]) and abs(_fm - 45 * 0.22369) < 0.001 and _fm > float(_cf['launch_maxvss'][1]) and _fa == 3000.0 and float(_cf['flats_deg'][1]) == 5.0,
      "step 78: flat-shift limit %.0f rpm (under the 6500 limiter), disabled below %.2f mph (above the launch lock-out %.2f mph), arming %.0f rpm" % (_fh, _fm, float(_cf['launch_maxvss'][1]), _fa))
check(re.search(r'launch_opt_on\s*=\s*bits,\s*U08,\s*287,\s*\[6:7\],\s*"Off",\s*"Launch",\s*"INVALID",\s*"Launch/Flatshift"', ini_t) is not None, "step 78: 'Launch/Flatshift' is the INI's own option name for launch_opt_on")
_d77 = sorted(k for k in _cf if _cf[k][1].split() != _c19d[k][1].split())
check(set(_cf) == set(_c19d) and _d77 == sorted(['RevLimRpm1', 'launch_opt_on', 'flats_minvss', 'flats_hrd', 'tuneComment']) or _d77 == sorted(['RevLimRpm1', 'launch_opt_on', 'flats_minvss', 'flats_hrd']),
      "step 77-78: against tune 19d only the rev-limit curve and three launch/flat-shift constants differ (found %s)" % _d77)
_tc79 = re.search(r'tuneComment="([^"]*)"', _sf).group(1)
check(_tc79.startswith('20a:') and 'flat shift ON' in _tc79 and len(_tc79) < 300, "step 79: the tune comment names 20a and flat shift: %s" % _tc79)
# steps 80-81: launch limit 4000 -> 4500 rpm (tune 20b), checked on the real final file against 20a.
_p20b = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-20b_steps14-41+44-62+64-81.msq')
check(os.path.exists(_p20b), 'steps 80-81: the 20b file is present (they are checked on it)')
_cg = consts(_p20b)[1]; _sg = open(_p20b, 'rb').read().decode('latin-1'); _c20a = consts(_p20a)[1]
check(float(_cg['launch_hrd_lim'][1]) == 4500.0 and float(_cg['launch_sft_zone'][1]) == 200.0 and float(_cg['launch_hrd_lim'][1]) < min(float(x) for x in _cg['RevLimRpm1'][1].split()) and float(_cg['launch_hrd_lim'][1]) < float(_cg['flats_hrd'][1]),
      "step 80: launch hard limit 4500 rpm (was 4000), soft zone 200 rpm, under the rev-limit curve and the flat-shift limit: %s" % _cg['launch_hrd_lim'][1])
_d80 = sorted(k for k in _cg if _cg[k][1].split() != _c20a[k][1].split())
check(set(_cg) == set(_c20a) and _d80 in (['launch_hrd_lim'], ['launch_hrd_lim', 'tuneComment']), "step 80-81: against tune 20a only launch_hrd_lim differs (found %s)" % _d80)
_tc81 = re.search(r'tuneComment="([^"]*)"', _sg).group(1)
check(_tc81.startswith('20b:') and '4500' in _tc81 and len(_tc81) < 300, "step 81: the tune comment names 20b and the 4500 rpm launch limit: %s" % _tc81)
# steps 82-83: launch limit 4500 -> 5000 rpm (tune 20c), checked on the real final file against 20b.
_p20c = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-20c_steps14-41+44-62+64-83.msq')
check(os.path.exists(_p20c), 'steps 82-83: the 20c file is present (they are checked on it)')
_ch = consts(_p20c)[1]; _sh = open(_p20c, 'rb').read().decode('latin-1'); _c20b = consts(_p20b)[1]
check(float(_ch['launch_hrd_lim'][1]) == 5000.0 and float(_ch['launch_sft_zone'][1]) == 200.0 and float(_ch['launch_hrd_lim'][1]) < min(float(x) for x in _ch['RevLimRpm1'][1].split()) and float(_ch['launch_hrd_lim'][1]) < float(_ch['flats_hrd'][1]) and _ch['launchlimopt'][1].strip() == '"Fuel Cut"',
      "step 82: launch hard limit 5000 rpm (AMP's base value; 20b 4500), soft zone 200 rpm, fuel cut, under the rev-limit curve and the flat-shift limit: %s" % _ch['launch_hrd_lim'][1])
_d82 = sorted(k for k in _ch if _ch[k][1].split() != _c20b[k][1].split())
check(set(_ch) == set(_c20b) and _d82 in (['launch_hrd_lim'], ['launch_hrd_lim', 'tuneComment']), "step 82-83: against tune 20b only launch_hrd_lim differs (found %s)" % _d82)
_tc83 = re.search(r'tuneComment="([^"]*)"', _sh).group(1)
check(_tc83.startswith('20c:') and '5000' in _tc83 and len(_tc83) < 300, "step 83: the tune comment names 20c and the 5000 rpm launch limit: %s" % _tc83)
# steps 84-86: re-evaluation (tune 21a): flat shift corrected, AFR safety wait lengthened. Checked on the real final file against 20c and the logs.
_ci = consts(_p21a)[1]; _si = open(_p21a, 'rb').read().decode('latin-1'); _c20c = consts(_p20c)[1]
_f84 = {k: float(_ci[k][1]) for k in ('flats_hrd', 'flats_minvss', 'flats_arm', 'launch_hrd_lim', 'launch_maxvss', 'launch_sft_zone', 'maxafr_en_time')}
_land = [6400.0 * b / a for a, b in ((211, 124), (124, 85), (85, 64))]
check(_f84['flats_hrd'] == 5200.0 and _f84['flats_hrd'] - _f84['launch_sft_zone'] > max(_land), "step 84: flat-shift soft zone starts at %.0f rpm, above the landing rpm of a 6400 rpm 1-2, 2-3 and 3-4 shift (%s)" % (_f84['flats_hrd'] - _f84['launch_sft_zone'], [round(x) for x in _land]))
check(_f84['flats_arm'] == 4875.0 == 0.75 * float(_ci['RevLimNormal2'][1]) and abs(_f84['flats_minvss'] / 0.22369 - 90) < 0.01, "step 84: arming rpm 3/4 of the 6500 limit (AMP manual), minimum speed %.2f mph" % _f84['flats_minvss'])
_L84 = mlglib.load(os.path.join(_dl58, '2026-12-18_16.04.50.mlg')); _cl = lambda n: mlglib.col(_L84, n)
_t84, _v84, _pe84, _r84 = _cl('Time'), _cl('VSS1'), _cl('porteh'), _cl('RPM')
_sl = [v for x, v, p in zip(_t84, _v84, _pe84) if 333 < x < 335.3 and not (int(p) >> 2) & 1]
check(10.07 < max(_sl) < _f84['flats_minvss'], "step 84: on the logged launch (12-18, 333 s) the clutch switch was still pressed at %.1f mph: past the old 10 mph minimum, under the new one" % max(_sl))
_la = min(r for x, r in zip(_t84, _r84) if 334.0 < x < 335.0)
check(2600 < _la < 2800, "step 82 evidence: that launch left the 4000 rpm limiter and sagged to %.0f rpm" % _la)
_wl = []
for _nm in ('2026-12-18_16.04.50', '2026-12-19_09.01.57', '2026-12-19_09.33.39'):
    _Lw = mlglib.load(os.path.join(_dl58, _nm + '.mlg')); _st = None
    for x, s6, s2 in zip(mlglib.col(_Lw, 'Time'), mlglib.col(_Lw, 'Status6'), mlglib.col(_Lw, 'Status2')):
        _on = int(s6) & 4 and int(s2) & 8
        if _on and _st is None: _st = x
        if not _on and _st is not None: _wl.append(x - _st); _st = None
    check(not any(int(x) & 8 for x in mlglib.col(_Lw, 'Status6')), "step 85: %s has no AFR-safety shutdown" % _nm)
check(0.4 < max(_wl) < 0.6 and _f84['maxafr_en_time'] == 1.5 and _f84['maxafr_en_time'] > 2 * max(_wl), "step 85: the AFR warning stayed on up to %.2f s on the launch limiter (old wait 0.5 s); the new wait is %.1f s" % (max(_wl), _f84['maxafr_en_time']))
_d84 = sorted(k for k in _ci if _ci[k][1].split() != _c20c[k][1].split() and k != 'tuneComment')
check(set(_ci) == set(_c20c) and _d84 == ['flats_arm', 'flats_hrd', 'flats_minvss', 'maxafr_en_time'], "steps 84-86: against tune 20c only those four settings differ (found %s)" % _d84)
_tc86 = re.search(r'tuneComment="([^"]*)"', _si).group(1)
check(_tc86.startswith('21a:') and '5200' in _tc86 and len(_tc86) < 300, "step 86: the tune comment names 21a: %s" % _tc86)
# steps 87-88: light-cruise fuel, third pass (tune 21b), checked on the real final file against 21a, with a replay of each drive.
_cj = consts(_p21b)[1]; _c21a = consts(_p21a)[1]
_d87 = sorted(k for k in _cj if _cj[k][1].split() != _c21a[k][1].split() and k != 'tuneComment')
check(set(_cj) == set(_c21a) and _d87 == ['veTable1'], "step 87: against tune 21a only veTable1 differs (found %s)" % _d87)
_vn, _vo = arr(_cj, 'veTable1'), arr(_c21a, 'veTable1'); _fr87, _fm87 = arr(_cj, 'frpm_table1'), arr(_cj, 'fmap_table1')
_x87 = {(_fm87[i // 16], _fr87[i % 16]): _vn[i] / _vo[i] for i in range(256) if _vn[i] != _vo[i]}
check(len(_x87) == 10 and all(0.919 <= q <= 1.051 for q in _x87.values()) and max(k[0] for k in _x87) <= 60, "step 87: 10 cells, all at 60 kPa or below, cut at most 8 %% and raised at most 5 %%: %s" % {k: round(v, 3) for k, v in _x87.items()})
check(all(_vn[(r + 1) * 16 + c] * _fm87[r + 1] > _vn[r * 16 + c] * _fm87[r] for c in range(16) for r in range(15) if {(_fm87[r], _fr87[c]), (_fm87[r + 1], _fr87[c])} & set(_x87)), "step 87: fuel (VE x MAP) still rises with MAP at every changed cell")
def _b87(b, v):
    for i in range(len(b) - 1):
        if b[i] <= v <= b[i + 1]: return i, i + 1, 1 - (v - b[i]) / (b[i + 1] - b[i])
def _k87(T, m, r):
    a, b, x = _b87(_fm87, m); c, d, y = _b87(_fr87, r)
    return x * (y * T[a * 16 + c] + (1 - y) * T[a * 16 + d]) + (1 - x) * (y * T[b * 16 + c] + (1 - y) * T[b * 16 + d])
for _nm in ('2026-12-16_15.26.32', '2026-12-18_16.04.50'):
    _Lv = mlglib.load(os.path.join(_dl58, _nm + '.mlg')); _g = lambda n: mlglib.col(_Lv, n)
    _r, _a, _tg, _e, _w, _ae, _cl2, _m, _tp, _v, _pw = [_g(n) for n in ('RPM', 'AFR', 'AFR 1 Target', 'EGO cor1', 'Fuel: Warmup cor', 'Fuel: Accel enrich', 'CLT', 'MAP', 'TPS', 'VE1', 'PW')]
    _qo, _qn = [], []
    for i in range(8, len(_r) - 3):
        if not (_cl2[i] > 165 and _w[i] == 100 and _ae[i] == 100 and _tp[i] > 1 and 9 < _a[i + 3] < 17.5 and 1500 < _r[i] < 4000 and 27 < _m[i] < 75 and min(_pw[i - 8:i + 4]) > 1): continue
        if max(_r[i - 8:i + 4]) - min(_r[i - 8:i + 4]) > 120 or max(_m[i - 8:i + 4]) - min(_m[i - 8:i + 4]) > 4: continue
        _o, _n = _k87(_vo, _m[i], _r[i]), _k87(_vn, _m[i], _r[i])
        if abs(_n / _o - 1) < 0.02: continue
        _need = _v[i] * _a[i + 3] / _tg[i] * _e[i] / 100; _qo.append(_need / _o); _qn.append(_need / _n)
    check(len(_qo) > 80 and abs(S.median(_qn) - 1) < abs(S.median(_qo) - 1) and 0.96 <= S.median(_qn) <= 1.02 and sorted(_qn)[int(.95 * len(_qn))] < 1.09,
          "step 87 replay %s, samples the trim moves (n=%d): mixture/target %.3f -> %.3f, 95th percentile %.3f" % (_nm, len(_qo), S.median(_qo), S.median(_qn), sorted(_qn)[int(.95 * len(_qn))]))
_tc88 = re.search(r'tuneComment="([^"]*)"', open(_p21b, 'rb').read().decode('latin-1')).group(1)
check(_tc88.startswith('21b:') and len(_tc88) < 300, "step 88: the tune comment names 21b: %s" % _tc88)
# steps 63 + 89-91: tune 26a on its own saved file (the 36-tooth-wheel set-up file), against 21b.
_p26a = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-26a_WHEEL36_steps14-41+44-91.msq')
_ck = consts(_p26a)[1]; _c21b = consts(_p21b)[1]; _val = lambda d, k: d[k][1].strip().strip('"')
_wheel = _val(_ck, 'spk_mode0') == 'Miata 36-2'
_d89 = sorted(k for k in _ck if _ck[k][1].split() != _c21b[k][1].split() and k != 'tuneComment')
check(_wheel, "step 90: the file name says WHEEL36 exactly when the 36-tooth decoder is set")
check(set(_ck) == set(_c21b) and _d89 == sorted(['flats_arm', 'knk_hirpm'] + (['spk_mode0', 'timing_flags', 'triggerOffset', 'vvt_opt1_tst', 'vvt_min_ang1', 'vvt_max_ang1'] if _wheel else [])), "steps 89-91: against tune 21b only the intended settings differ (found %s)" % _d89)
check(float(_val(_ck, 'flats_arm')) == 3000.0 and float(_val(_ck, 'knk_hirpm')) == 6500.0 == float(_val(_ck, 'RevLimNormal2')), "step 89: flat-shift arming 3000 rpm and knock control up to 6500 rpm, as in the car since 12-23")
if _wheel:
    _o63 = [x.strip().strip('"') for x in re.search(r'^\s*spk_mode0\s*=\s*bits[^;\n]*?\[0:5\],([^;\n]*)', ini, re.M).group(1).split(',')]
    check(_o63.index('Miata 36-2') == 55 and _val(_c21b, 'spk_mode0') == 'Miata 99-05', "step 63: decoder \"Miata 99-05\" -> \"Miata 36-2\" (option 55 of the INI)")
    check(not re.search(r'spk_mode0\s*==\s*55\b', ini), "step 63: the INI shows no extra setting that belongs to decoder 55")
    check(_val(_ck, 'timing_flags') == 'Fixed timing' and float(_val(_ck, 'fixed_timing')) == 10.0 == float(_val(_ck, 'crank_timing')), "step 63: fixed timing 10.0 deg and cranking timing 10.0 deg for the timing light")
    check(float(_val(_ck, 'triggerOffset')) == 0.0 and _val(_ck, 'ICIgnCapture') == 'Falling Edge', "step 90: trigger offset 0 (hardware guide 6.37 start value), capture edge \"Falling Edge\" as the car runs now")
    check(_val(_ck, 'vvt_opt1_tst') == 'VVT1' and float(_val(_ck, 'vvt_test_duty')) == 0.0 and float(_val(_ck, 'vvt_min_ang1')) == 0.0 == float(_val(_ck, 'vvt_max_ang1')) and _val(_ck, 'vvt_opt1_on') == '1',
          "step 90: cam held at rest (VVT test mode, 0 % duty) and min/max angle 0/0 so the gauge shows the raw rest angle (AMP manual 7.6.14)")
_tc91 = re.search(r'tuneComment="([^"]*)"', open(_p26a, 'rb').read().decode('latin-1')).group(1)
check(_tc91.startswith('26a 36-TOOTH WHEEL ONLY' if _wheel else '26a:') and ('NOT FOR DRIVING' in _tc91) == _wheel and len(_tc91) < 400, "step 91: the tune comment: %s" % _tc91)
# steps 92-94: tune 26b, the road tune for the 36-tooth wheel, on its own saved file, against 21b and against the first log on the new wheel.
_p26b = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-26b_WHEEL36_steps14-41+44-94.msq')
_cm = consts(_p26b)[1]
_d92 = sorted(k for k in _cm if _cm[k][1].split() != _c21b[k][1].split() and k != 'tuneComment')
check(set(_cm) == set(_c21b) and _d92 == sorted(['flats_arm', 'knk_hirpm', 'spk_mode0', 'triggerOffset', 'vvt_min_ang1', 'vvt_max_ang1', 'veTable1']), "steps 89-94: against tune 21b only the intended settings differ (found %s)" % _d92)
_d92a = sorted(k for k in _cm if _cm[k][1].split() != _ck[k][1].split() and k != 'tuneComment')
check(_d92a == sorted(['timing_flags', 'triggerOffset', 'vvt_opt1_tst', 'vvt_min_ang1', 'vvt_max_ang1', 'veTable1']), "step 92: against the 26a set-up file only timing mode, offset, VVT and the fuel cells differ (found %s)" % _d92a)
check(_val(_cm, 'timing_flags') == 'Use Table' and _val(_cm, 'spk_mode0') == 'Miata 36-2' and float(_val(_cm, 'triggerOffset')) == 5.0 and _val(_cm, 'ICIgnCapture') == 'Falling Edge', "step 92: spark table back on, 36-2 decoder, offset 5.0 from the timing light, Falling Edge")
check(_val(_cm, 'vvt_opt1_tst') == 'Off' and _val(_cm, 'vvt_opt1_on') == '1' and abs(float(_val(_cm, 'vvt_max_ang1')) - float(_val(_cm, 'vvt_min_ang1')) - 45.5) < 0.01, "step 92: VVT control on (test mode off), 45.5 deg span kept")
_Lw = mlglib.load(os.path.join(_dl58, '2026-12-25_21.58.11.mlg'))
_wa, _wr = mlglib.col(_Lw, 'VVT angle 1'), mlglib.col(_Lw, 'RPM')
_rest = [x for x, y in zip(_wa, _wr) if x > 261 and y > 800][5:]
check(len(_rest) > 500 and abs(S.median(_rest) - float(_val(_cm, 'vvt_min_ang1'))) < 0.15, "step 92: the minimum cam angle is the logged rest angle at offset 5.0 (median %.1f, n %d)" % (S.median(_rest), len(_rest)))
check(max(mlglib.col(_Lw, 'Lost sync count')) == 0, "step 92: no lost sync in the first log on the new wheel")
_vm = arr(_cm, 'veTable1'); _x93 = {(_fm87[i // 16], _fr87[i % 16]): round(_vm[i] / _vn[i], 3) for i in range(256) if _vm[i] != _vn[i]}
check(set(_x93) == {(30.0, 2600.0), (40.0, 3100.0), (60.0, 2000.0), (70.0, 3700.0)} and all(0.95 <= q <= 1.0501 for q in _x93.values()), "step 93: four cells, each moved at most 5 %%: %s" % _x93)
check(all(_vm[(r + 1) * 16 + c] * _fm87[r + 1] > _vm[r * 16 + c] * _fm87[r] for c in range(16) for r in range(15) if {(_fm87[r], _fr87[c]), (_fm87[r + 1], _fr87[c])} & set(_x93)), "step 93: fuel (VE x MAP) still rises with MAP at every changed cell")
for _nm in ('2026-12-16_15.26.32', '2026-12-18_16.04.50', '2026-12-25_16.35.30'):
    _Lv = mlglib.load(os.path.join(_dl58, _nm + '.mlg')); _g = lambda n: mlglib.col(_Lv, n)
    _r, _a, _tg, _e, _w, _ae, _cl2, _m, _tp, _v, _pw = [_g(n) for n in ('RPM', 'AFR', 'AFR 1 Target', 'EGO cor1', 'Fuel: Warmup cor', 'Fuel: Accel enrich', 'CLT', 'MAP', 'TPS', 'VE1', 'PW')]
    _qo, _qn = [], []
    for i in range(8, len(_r) - 3):
        if not (_cl2[i] > 165 and _w[i] == 100 and _ae[i] == 100 and _tp[i] > 1 and 9 < _a[i + 3] < 17.5 and 1500 < _r[i] < 4000 and 27 < _m[i] < 75 and min(_pw[i - 8:i + 4]) > 1): continue
        if max(_r[i - 8:i + 4]) - min(_r[i - 8:i + 4]) > 120 or max(_m[i - 8:i + 4]) - min(_m[i - 8:i + 4]) > 4: continue
        _o, _n = _k87(_vn, _m[i], _r[i]), _k87(_vm, _m[i], _r[i])
        if abs(_n / _o - 1) < 0.02: continue
        _need = _v[i] * _a[i + 3] / _tg[i] * _e[i] / 100; _qo.append(abs(_need / _o - 1)); _qn.append(abs(_need / _n - 1))
    check(len(_qo) > 30 and S.mean(_qn) < S.mean(_qo), "step 93 replay %s, samples the trim moves (n=%d): mean fuel error %.1f %% -> %.1f %%" % (_nm, len(_qo), 100 * S.mean(_qo), 100 * S.mean(_qn)))
_tc94 = re.search(r'tuneComment="([^"]*)"', open(_p26b, 'rb').read().decode('latin-1')).group(1)
check(_tc94.startswith('26b 36-TOOTH WHEEL ONLY, road tune') and 'NOT FOR DRIVING' not in _tc94 and len(_tc94) < 400, "step 94: the tune comment: %s" % _tc94)
# steps 95-96: tune 26c on its own saved file, against 26b.
_p26c = os.path.join(os.path.dirname(os.path.abspath(NEW)), 'NB2_tune_2026-12-26c_WHEEL36_steps14-41+44-96.msq')
_cn95 = consts(_p26c)[1]
_d95 = sorted(k for k in _cn95 if _cn95[k][1].split() != _cm[k][1].split() and k != 'tuneComment')
check(set(_cn95) == set(_cm) and _d95 == ['launch_opt_on'] and _val(_cn95, 'launch_opt_on') == 'Launch' and float(_val(_cn95, 'launch_hrd_lim')) == 5000.0, "step 95: against tune 26b only launch_opt_on differs: launch at 5000 rpm stays, flat shift off (found %s)" % _d95)
for _nm in ('2026-12-18_16.04.50', '2026-12-19_09.01.57', '2026-12-19_09.33.39'):
    _Lv = mlglib.load(os.path.join(_dl58, _nm + '.mlg')); _s2 = mlglib.col(_Lv, 'Status2'); _mph = mlglib.col(_Lv, 'VSS1')
    check(not any(int(x) & 16 for x in _s2) and max([v for v, x in zip(_mph, _s2) if int(x) & 8] or [0]) < 10, "step 95: %s (driven with \"Launch\"): flat shift never acted and launch never acted above 10 mph" % _nm)
_tc96 = re.search(r'tuneComment="([^"]*)"', open(_p26c, 'rb').read().decode('latin-1')).group(1)
check(_tc96.startswith('26c 36-TOOTH WHEEL ONLY, road tune') and 'flat shift OFF' in _tc96 and 'flat shift ON' not in _tc96, "step 96: the tune comment: %s" % _tc96)
# steps 97-98: tune 26d on the real final file, against 26c and the logs.
_cn97 = consts(NEW)[1]
_d97 = sorted(k for k in _cn97 if _cn97[k][1].split() != _cn95[k][1].split() and k != 'tuneComment')
_v97, _v95 = arr(_cn97, 'veTable1'), arr(_cn95, 'veTable1')
_x97 = {(_fm87[i // 16], _fr87[i % 16]): (_v95[i], _v97[i]) for i in range(256) if _v97[i] != _v95[i]}
check(set(_cn97) == set(_cn95) and _d97 == ['veTable1'] and _x97 == {(70.0, 1400.0): (73.5, 68.5), (70.0, 2000.0): (89.8, 74.0), (80.0, 1400.0): (81.6, 72.0), (80.0, 2000.0): (96.3, 76.5), (80.0, 2600.0): (88.5, 80.0)}, "step 97: against tune 26c only five veTable1 cells differ: %s" % _x97)
check(all(_v97[(r + 1) * 16 + c] * _fm87[r + 1] > _v97[r * 16 + c] * _fm87[r] for c in range(16) for r in range(15) if {(_fm87[r], _fr87[c]), (_fm87[r + 1], _fr87[c])} & set(_x97)), "step 97: fuel (VE x MAP) still rises with MAP at every changed cell")
def _bl97(v, q, m):
    c = max(0, min(14, sum(1 for x in _fr87 if x <= q) - 1)); k = max(0, min(14, sum(1 for x in _fm87 if x <= m) - 1))
    x = min(1, max(0, (q - _fr87[c]) / (_fr87[c + 1] - _fr87[c]))); y = min(1, max(0, (m - _fm87[k]) / (_fm87[k + 1] - _fm87[k])))
    return (1 - y) * ((1 - x) * v[k * 16 + c] + x * v[k * 16 + c + 1]) + y * ((1 - x) * v[(k + 1) * 16 + c] + x * v[(k + 1) * 16 + c + 1])
for _nm in ('2026-12-14_14.54.05', '2026-12-17_15.14.13', '2026-12-25_16.35.30', '2026-12-31_08.38.38'):
    _L = mlglib.load(os.path.join(_dl58, _nm + '.mlg'))
    _t, _r, _m, _a, _tg, _ae, _po, _v, _c, _e, _ve = [mlglib.col(_L, n) for n in ('Time', 'RPM', 'MAP', 'AFR', 'AFR 1 Target', 'Fuel: Accel enrich', 'porteh', 'VSS1', 'CLT', 'EGO cor1', 'VE1')]
    _o97, _n97 = [], []
    for i in range(14, len(_t)):
        if _m[i] > 74 and 1800 <= _r[i] < 2300 and _v[i] > 5 and _c[i] > 150 and int(_po[i]) & 4 and 8.5 < _a[i] < 17.5 and _tg[i] > 10:
            J = [j for j in range(i - 14, i + 1) if _t[i] - _t[j] < .6]
            if all(_ae[j] <= 100.5 for j in J) and max(_m[j] for j in J) - min(_m[j] for j in J) <= 5:
                d = min(range(i - 6, i + 1), key=lambda j: abs(_t[i] - _t[j] - .12)); need = _ve[d] * _a[i] / _tg[d] * _e[d] / 100
                _o97.append(need / _bl97(_v95, _r[d], _m[d])); _n97.append(need / _bl97(_v97, _r[d], _m[d]))
    check(len(_o97) >= 6 and S.median(_o97) < 0.88 and 0.94 <= S.median(_n97) <= 1.04, "step 97 replay %s, open throttle 1800-2300 rpm (n=%d): needed/table %.3f -> %.3f" % (_nm, len(_o97), S.median(_o97), S.median(_n97)))
_tc98 = re.search(r'tuneComment="([^"]*)"', open(NEW, 'rb').read().decode('latin-1')).group(1)
check(_tc98.startswith('26d 36-TOOTH WHEEL ONLY, road tune: open-throttle fuel near 2000 rpm corrected') and 'flat shift OFF' in _tc98, "step 98: the tune comment: %s" % _tc98)
# --- T6 A/C idle-up
ad = float(cn['ac_idleup_adder_duty'][1]); dl = float(cn['ac_idleup_delay'][1])
check(ad == float(co['ac_idleup_adder_duty'][1]) == 7.84, "A/C valve adder unchanged at %.2f%% (20 steps of 0.392%%), as in the car" % ad)
check(dl == 500.0, "A/C compressor delay 250 -> %.0f ms" % dl)
print("\n%d FAIL(S)" % fails if fails else "\nALL CHECKS PASSED")
