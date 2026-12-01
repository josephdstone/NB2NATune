r"""Mixture error while the VVT cam is moving vs still, at steady throttle (the 12-01 finding).
Usage: py -3 tools\camlean.py LOGS...    (wildcards are expanded by the script)
Samples: 1000-2800 rpm, TPS > 3, |TPSdot| <= 3, accel enrichment finished (=100), wideband valid (lag-shifted 3 samples).
Prints measured AFR / target (1.00 = on target, above = lean) by cam rate (deg/s) and returns (still, moving) medians."""
import sys, os, glob, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib
def expand(args):
    out = []
    for a in args:
        h = sorted(glob.glob(a)) if any(ch in a for ch in '*?[') else []
        out += h if h else [a]
    return out
def samples(paths):
    rows = []
    for p in expand(paths):
        try: L = mlglib.load(p)
        except Exception: continue
        nm = L['names']
        if not all(x in nm for x in ('VVT angle 1', 'TPSdot', 'AFR 1 Target')): continue
        c = lambda n: mlglib.col(L, n)
        t, rpm, tps, afr, tgt, ae, va, td = (c(x) for x in ['Time', 'RPM', 'TPS', 'AFR', 'AFR 1 Target', 'Fuel: Accel enrich', 'VVT angle 1', 'TPSdot'])
        for i in range(10, len(t) - 4):
            if t[i] != t[i] or not (1000 < rpm[i] < 2800) or tps[i] < 3 or ae[i] != 100 or abs(td[i]) > 3: continue
            a = afr[i+3]
            if not (9 < a < 19 and abs(a - 7.4) > 0.06) or t[i] - t[i-3] <= 0: continue
            rows.append(((va[i] - va[i-3]) / (t[i] - t[i-3]), a / tgt[i]))
    return rows
def report(rows):
    still = [f for r, f in rows if abs(r) < 5]; mov = [f for r, f in rows if r >= 5]
    print('steady-throttle samples: %d' % len(rows))
    for lo, hi in ((-1e9, -20), (-20, -5), (-5, 5), (5, 20), (20, 60), (60, 1e9)):
        v = sorted(f for r, f in rows if lo <= r < hi)
        if len(v) >= 8: print('   cam %6s to %5s deg/s  n=%4d  median %.3f  p75 %.3f' % ('-inf' if lo < -1e8 else lo, 'inf' if hi > 1e8 else hi, len(v), S.median(v), v[3*len(v)//4]))
    return (S.median(still) if still else None, S.median(mov) if mov else None, len(still), len(mov))
if __name__ == '__main__':
    report(samples(sys.argv[1:]))
