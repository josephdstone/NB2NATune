import sys, glob, os, statistics as S, collections, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlglib
import glob as _glob
def expand(args):
    """Expand wildcards ourselves: Windows shells pass *.mlg through unexpanded."""
    out = []
    for a in args:
        hits = sorted(_glob.glob(a)) if any(ch in a for ch in '*?[') else []
        out += hits if hits else [a]
    return out
s = open(sys.argv[1], encoding='latin1').read()
def arr(n): return [float(x) for x in re.search(r'name="%s"[^>]*>(.*?)</constant>' % n, s, re.S).group(1).split()]
frpm, fmap, ve = arr('frpm_table1'), arr('fmap_table1'), arr('veTable1')
def bracket(bins, v):
    if v <= bins[0]: return 0, 0, 1.0
    if v >= bins[-1]: return len(bins)-1, len(bins)-1, 1.0
    for i in range(len(bins)-1):
        if bins[i] <= v <= bins[i+1]:
            f = (v - bins[i]) / (bins[i+1] - bins[i]); return i, i+1, 1-f
W = collections.defaultdict(float); WF = collections.defaultdict(float); vals = collections.defaultdict(list)
for p in expand(sys.argv[2:]):
    try: L = mlglib.load(p)
    except Exception: continue
    names = L['names']
    if not all(n in names for n in ("AFR 1 Target","EGO cor1","Fuel: Warmup cor","Fuel: Accel enrich")): continue
    c = lambda n: mlglib.col(L, n)
    mapn = next(n for n in names if n.upper().startswith('MAP'))
    rpm, afr, tgt, ego, wue, ae, clt, mp, eng = c("RPM"), c("AFR"), c("AFR 1 Target"), c("EGO cor1"), c("Fuel: Warmup cor"), c("Fuel: Accel enrich"), c("CLT"), c(mapn), c("Engine")
    # wideband lag ~ 3 samples (~0.2 s): compare AFR at i+3 with conditions at i
    for i in range(8, len(rpm)-3):
        j = i + 3
        if not (clt[i] > 165 and wue[i] == 100 and ae[i] == 100 and rpm[i] > 600 and not int(eng[i]) & 4): continue
        if abs(afr[j]-7.4) < 0.06 or afr[j] > 19 or afr[j] < 9: continue
        w = range(i-8, j+1)
        if max(rpm[k] for k in w) - min(rpm[k] for k in w) > 120: continue
        if max(mp[k] for k in w) - min(mp[k] for k in w) > 4: continue
        f = afr[j] / tgt[i] * ego[i] / 100.0
        r0, r1, wr = bracket(fmap, mp[i]); c0, c1, wc = bracket(frpm, rpm[i])
        for (r, cc, wt) in ((r0, c0, wr*wc), (r0, c1, wr*(1-wc)), (r1, c0, (1-wr)*wc), (r1, c1, (1-wr)*(1-wc))):
            if wt <= 0: continue
            W[(r, cc)] += wt; WF[(r, cc)] += wt * f
            if wt > 0.25: vals[(r, cc)].append(f)
prop = {}
print("cell (MAP,rpm)  weight  mean factor  spread(IQR)  current VE -> proposed")
for k in sorted(W):
    if W[k] < 60: continue
    m = WF[k] / W[k]; v = sorted(vals[k])
    if len(v) < 30: continue
    iqr = v[3*len(v)//4] - v[len(v)//4]
    r, cc = k; cur = ve[r*16 + cc]
    corr = max(0.92, min(1.08, m))
    ok = iqr < 0.08 and abs(m - 1) >= 0.02
    new = round(cur * corr, 1) if ok else cur
    if ok: prop["%d,%d" % (r, cc)] = new
    print("  %5.0f %5.0f  %7.0f   %.3f      %.3f   %5.1f -> %5.1f %s" % (fmap[r], frpm[cc], W[k], m, iqr, cur, new, "APPLY" if ok else ""))
