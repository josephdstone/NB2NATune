"""Full-throttle cam sweep: which WOT cam target gives the most air (and acceleration) per rpm band.
Usage: python3 -I camsweep.py BASE_TUNE.msq LOG.mlg...   (BASE_TUNE = the tune the sweep files were built from, e.g. 16c)

Each full-throttle pull (TPS > 85 for over 1 s, 2000 rpm and up) is labelled with its cam offset: the median of the logged
'VVT target 1' minus BASE_TUNE's vvt_timing1 at the same rpm and % baro, over samples where the base target is 5 deg or more,
rounded to 1 deg. So pulls on 16c read +0, on the sweep files +3 / -3, whatever log they are in.
Per pull and 500-rpm band:
  airflow  = wideband / target x EGO / 100 (AFR 3 samples later; first 0.5 s after the tip-in, accel enrichment and warm-up
             left out), as in pullcheck.py. With the same VE table, more air reads leaner, so a higher value = more air.
  cam err  = 'VVT angle 1' - 'VVT target 1' (the sweep only counts where the cam reached its target).
  rpm/s    = least-squares slope within the band, per gear (from rpm / VSS1: 211/124/85/64/52 rpm per mph = 1st-5th).
A band's verdict needs 2+ pulls at an offset and at +0, and a difference over 1 %."""
import sys, os, re, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LAG, SETTLE = 3, 0.5
GEARS = {1: 211, 2: 124, 3: 85, 4: 64, 5: 52}   # rpm per mph, 12-14 14:54 drive

def tune_cam(p):
    s = open(p, 'rb').read().decode('latin-1')
    arr = lambda n: [float(x) for x in re.search(r'name="%s"[^>]*>(.*?)</constant>' % n, s, re.S).group(1).split()]
    return arr('vvt_timing1'), arr('vvt_timing_rpm'), arr('vvt_timing_load')

def _br(b, v):
    if v <= b[0]: return 0, 0, 1.0
    if v >= b[-1]: return len(b) - 1, len(b) - 1, 1.0
    for i in range(len(b) - 1):
        if b[i] <= v <= b[i + 1]: return i, i + 1, 1 - (v - b[i]) / (b[i + 1] - b[i])

def cam_target(tab, rpmb, loadb, rpm, load):
    r0, r1, wr = _br(loadb, load); c0, c1, wc = _br(rpmb, rpm); n = len(rpmb)
    return (tab[r0*n+c0]*wr*wc + tab[r0*n+c1]*wr*(1-wc) + tab[r1*n+c0]*(1-wr)*wc + tab[r1*n+c1]*(1-wr)*(1-wc))

def pulls(c, tab, rpmb, loadb):
    """c: dict of equal-length lists (t, rpm, map, baro, tps, afr, tgt, ego, ae, wue, vtg, vang, vss, krtd).
    Returns a list of pulls: {offset, gear, krtd, bands: {band: {'air': [...], 'err': [...], 'pts': [(t, rpm)]}}}."""
    n = len(c['t']); out = []; i = 0
    while i < n:
        if not c['tps'][i] > 85: i += 1; continue
        a = i
        while i < n and c['tps'][i] > 85: i += 1
        b = i - 1
        if c['t'][b] - c['t'][a] <= 1.0: continue
        offs, bands, gears = [], {}, []
        for k in range(a, b + 1):
            if c['rpm'][k] < 2000: continue
            load = 100.0 * c['map'][k] / c['baro'][k]
            base = cam_target(tab, rpmb, loadb, c['rpm'][k], load)
            if base >= 5.0: offs.append(c['vtg'][k] - base)
            if c['vss'][k] > 5: gears.append(c['rpm'][k] / c['vss'][k])
            d = bands.setdefault(int(c['rpm'][k] // 500 * 500), {'air': [], 'err': [], 'pts': []})
            d['pts'].append((c['t'][k], c['rpm'][k])); d['err'].append(c['vang'][k] - c['vtg'][k])
            if c['t'][k] - c['t'][a] < SETTLE or k + LAG >= n or c['ae'][k] != 100 or c['wue'][k] > 101: continue
            w = c['afr'][k + LAG]
            if abs(w - 7.4) < 0.06 or not 9 < w < 19: continue
            d['air'].append(w / c['tgt'][k] * c['ego'][k] / 100.0)
        if not offs: continue
        g = st.median(gears) if gears else 0
        out.append({'t': c['t'][a], 'offset': round(st.median(offs)), 'gear': min(GEARS, key=lambda k: abs(GEARS[k] - g)) if g else 0,
                    'krtd': max(c['krtd'][a:b + 1]), 'bands': bands})
    return out

def slope(pts):
    if len(pts) < 4: return None
    mt = sum(p[0] for p in pts) / len(pts); mr = sum(p[1] for p in pts) / len(pts)
    den = sum((p[0] - mt) ** 2 for p in pts)
    return sum((p[0] - mt) * (p[1] - mr) for p in pts) / den if den else None

def summarise(all_pulls):
    """{band: {offset: {'air': [per-pull medians], 'err': [...], 'rps': {gear: [...]}}}}"""
    S = {}
    for p in all_pulls:
        for band, d in p['bands'].items():
            e = S.setdefault(band, {}).setdefault(p['offset'], {'air': [], 'err': [], 'rps': {}})
            if len(d['air']) >= 3: e['air'].append(st.median(d['air']))
            if d['err']: e['err'].append(st.median(d['err']))
            s = slope(d['pts'])
            if s is not None and p['gear']: e['rps'].setdefault(p['gear'], []).append(s)
    return S

def verdicts(S, minpulls=2, minpct=1.0):
    out = {}
    for band, offs in S.items():
        if 0 not in offs or len(offs[0]['air']) < minpulls or not any(o != 0 and len(e['air']) >= minpulls for o, e in offs.items()): continue
        b0 = st.median(offs[0]['air']); best, gain = 0, 0.0
        for o, e in offs.items():
            if o == 0 or len(e['air']) < minpulls: continue
            g = 100.0 * (st.median(e['air']) / b0 - 1)
            if g > gain and g > minpct: best, gain = o, g
        out[band] = (best, gain)
    return out

def load_log(p):
    import mlglib
    L = mlglib.load(p); nm = L['names']; col = lambda k: mlglib.col(L, k)
    mapn = next(x for x in nm if x.upper().startswith('MAP')); tpsn = next(x for x in nm if x.upper().startswith('TPS'))
    keys = dict(t='Time', rpm='RPM', map=mapn, baro='Barometer', tps=tpsn, afr='AFR', tgt='AFR 1 Target', ego='EGO cor1',
                ae='Fuel: Accel enrich', wue='Fuel: Warmup cor', vtg='VVT target 1', vang='VVT angle 1', vss='VSS1')
    c = {k: col(v) for k, v in keys.items()}
    c['krtd'] = col('SPK: Knock retard') if 'SPK: Knock retard' in nm else [0.0] * len(c['t'])
    return c

if __name__ == '__main__':
    import glob
    tab, rpmb, loadb = tune_cam(sys.argv[1])
    P = []
    for a in sys.argv[2:]:
        for p in (sorted(glob.glob(a)) if any(ch in a for ch in '*?[') else [a]):
            for q in pulls(load_log(p), tab, rpmb, loadb):
                q['log'] = os.path.basename(p); P.append(q)
    for q in P:
        print("%s t %7.1f  cam offset %+d  gear %d  knock retard max %.1f%s" % (q['log'], q['t'], q['offset'], q['gear'], q['krtd'], '  <-- KNOCK' if q['krtd'] > 0 else ''))
    S = summarise(P); V = verdicts(S)
    print("\nband   offset  pulls  airflow (median, min-max)  cam err   rpm/s by gear")
    for band in sorted(S):
        for o in sorted(S[band]):
            e = S[band][o]
            air = "%.3f (%.3f-%.3f)" % (st.median(e['air']), min(e['air']), max(e['air'])) if e['air'] else "-"
            err = "%+.1f" % st.median(e['err']) if e['err'] else "-"
            rps = ", ".join("gear %d: %.0f" % (g, st.median(v)) for g, v in sorted(e['rps'].items()))
            print("%5d   %+3d    %3d   %-26s  %6s   %s" % (band, o, len(e['air']), air, err, rps))
        if band in V:
            b, g = V[band]
            print("        -> %s" % ("best: offset %+d (%.1f %% more air than +0)" % (b, g) if b else "keep the current target (no offset gains over 1 %)"))
