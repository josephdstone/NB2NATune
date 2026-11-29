import sys, os, statistics as S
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
P5 = [0, 25, 50, 75, 100, 125, 150, 175, 200, 225]
OLD_PCT = [47, 43, 39, 37, 35, 34, 34, 35, 37, 40]; OLD_CNT = [350, 330, 310, 290, 270, 250, 230, 210, 180, 150]
NEW_PCT = [47, 43, 39, 37, 35, 34, 34, 28, 29, 31]; NEW_CNT = [520, 520, 520, 500, 270, 250, 230, 330, 330, 300]   # built tune = car, 11-29
def interp(xs, ys, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs)-1):
        if xs[i] <= x <= xs[i+1]: return ys[i] + (ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])
def ase(pct, cnt, clt, n): return max(0.0, interp(P5, pct, clt) * (1 - n / interp(P5, cnt, clt)))
def run(path, verbose=True):
    L = mlglib.load(path); c = lambda q: mlglib.col(L, q)
    t, rpm, afr, wue, eng, clt = c("Time"), c("RPM"), c("AFR"), c("Fuel: Warmup cor"), c("Engine"), c("CLT")
    # fire = first sample with rpm > 400 after cranking
    f = next(i for i in range(len(t)) if rpm[i] > 400 and int(eng[i]) & 1)
    C = clt[f]; n = 0.0; out = []
    for i in range(f, len(t)-3):
        if i > f: n += rpm[i] / 30.0 * (t[i] - t[i-1])        # ignition events (4-cyl: 2 per rev)
        dt = t[i] - t[f]
        if dt > 14: break
        a_old, a_new = ase(OLD_PCT, OLD_CNT, C, n), ase(NEW_PCT, NEW_CNT, C, n)
        logged = wue[i] - interp([-40, -20, 0, 18, 35.2, 60, 100.5, 136, 158, 171.6], [172, 168, 162, 155, 148, 130, 109, 105, 102, 100], C) if C < 172 else wue[i] - 100
        out.append((dt, a_old, logged, afr[i+3], afr[i+3] * (100 + a_old) / (100 + a_new), rpm[i]))
    return C, out
if __name__ == '__main__':
    for p in expand(sys.argv[1:]):
        C, out = run(p)
        print("%s  CLT %.0f F" % (os.path.basename(p)[:19], C))
        err = [abs(o[1] - o[2]) for o in out if o[0] < 9]
        print("   model check: modelled vs logged ASE %%, median |error| %.1f, max %.1f" % (S.median(err), max(err)))
        print("   s after fire: ASE old/new %%, AFR observed -> predicted with new ASE")
        for o in out:
            if abs(o[0]*2 - round(o[0]*2)) < 0.035 and o[0] <= 12:
                print("     %4.1f  %4.1f/%4.1f  %4.1f -> %4.1f   rpm %4.0f" % (o[0], o[1], o[4] and o[1] if False else o[1], o[3], o[4], o[5]) if False else "     %4.1f  %4.1f/%4.1f   %4.1f -> %4.1f   rpm %4.0f" % (o[0], o[1], ase(NEW_PCT, NEW_CNT, C, 0) * 0 + (o[3]*(100+o[1])/o[4] - 100), o[3], o[4], o[5]))
