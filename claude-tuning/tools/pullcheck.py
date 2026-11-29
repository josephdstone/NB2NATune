"""Full-throttle pull analysis: per-VE-cell fuel correction from wideband vs target (EGO divided out).
Usage: python3 -I pullcheck.py <tune.msq> <log.mlg>...   (or import analyse() for testing)"""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LAG = 3            # samples of wideband transport delay (~0.2 s at 15 Hz)
SETTLE = 0.5       # s after a tip-in before trusting AFR (accel enrichment / wall film)
def tune_tables(p):
    s = open(p, 'rb').read().decode('latin-1')
    arr = lambda n: [float(x) for x in re.search(r'name="%s"[^>]*>(.*?)</constant>' % n, s, re.S).group(1).split()]
    return arr('veTable1'), arr('frpm_table1'), arr('fmap_table1')
def bracket(b, v):
    if v <= b[0]: return 0, 0, 1.0
    if v >= b[-1]: return len(b)-1, len(b)-1, 1.0
    for i in range(len(b)-1):
        if b[i] <= v <= b[i+1]: return i, i+1, 1 - (v-b[i])/(b[i+1]-b[i])
def analyse(samples, frpm, fmap):
    """samples: list of dicts with t,rpm,map,tps,afr,tgt,ego,ae,wue. Returns {(row,col): (weight, factor)}"""
    W = collections.defaultdict(float); F = collections.defaultdict(float)
    tip = None
    for i, s in enumerate(samples):
        if s['tps'] > 85 and (i == 0 or samples[i-1]['tps'] <= 85): tip = s['t']
        if s['tps'] <= 85: tip = None
        if tip is None or s['t'] - tip < SETTLE or i + LAG >= len(samples): continue
        if s['rpm'] < 2000 or s['ae'] != 100 or s['wue'] > 101: continue
        a = samples[i+LAG]['afr']
        if abs(a - 7.4) < 0.06 or not 9 < a < 19: continue
        f = a / s['tgt'] * s['ego'] / 100.0
        r0, r1, wr = bracket(fmap, s['map']); c0, c1, wc = bracket(frpm, s['rpm'])
        for r, c, w in ((r0, c0, wr*wc), (r0, c1, wr*(1-wc)), (r1, c0, (1-wr)*wc), (r1, c1, (1-wr)*(1-wc))):
            if w > 0: W[(r, c)] += w; F[(r, c)] += w * f
    return {k: (W[k], F[k]/W[k]) for k in W}
def report(res, ve, frpm, fmap, minw=3.0, cap=0.10):
    out = []
    for (r, c), (w, f) in sorted(res.items()):
        if w < minw: continue
        cur = ve[r*16+c]; new = round(cur * max(1-cap, min(1+cap, f)), 1)
        out.append((fmap[r], frpm[c], w, f, cur, new))
    return out
if __name__ == '__main__':
    import mlglib
    import glob as _glob
    def expand(args):
        """Expand wildcards ourselves: Windows shells pass *.mlg through unexpanded."""
        out = []
        for a in args:
            hits = sorted(_glob.glob(a)) if any(ch in a for ch in '*?[') else []
            out += hits if hits else [a]
        return out
    ve, frpm, fmap = tune_tables(sys.argv[1])
    for p in expand(sys.argv[2:]):
        L = mlglib.load(p); nm = L['names']; col = lambda n: mlglib.col(L, n)
        mapn = next(n for n in nm if n.upper().startswith('MAP')); tpsn = next(n for n in nm if n.upper().startswith('TPS'))
        keys = dict(t="Time", rpm="RPM", map=mapn, tps=tpsn, afr="AFR", tgt="AFR 1 Target", ego="EGO cor1", ae="Fuel: Accel enrich", wue="Fuel: Warmup cor")
        cols = {k: col(v) for k, v in keys.items()}
        samples = [{k: cols[k][i] for k in keys} for i in range(len(cols['t']))]
        print(p)
        for m, r, w, f, cur, new in report(analyse(samples, frpm, fmap), ve, frpm, fmap):
            print("  MAP %5.0f rpm %5.0f  weight %5.1f  fuel factor %.3f  VE %5.1f -> %5.1f" % (m, r, w, f, cur, new))
