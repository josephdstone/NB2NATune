import sys, glob, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlglib
base = sys.argv[1]; day = sys.argv[2]
for p in sorted(glob.glob(os.path.join(base, day + "*.mlg"))):
    L = mlglib.load(p); n = len(L['rows'])
    if n < 10: continue
    c = lambda nm: mlglib.col(L, nm)
    t, rpm, eng, afr = c("Time"), c("RPM"), c("Engine"), c("AFR")
    ci = next((i for i in range(n) if int(eng[i]) & 2 and (i == 0 or not int(eng[i-1]) & 2)), None)
    inv = [abs(a - 7.4) < 0.06 for a in afr]
    segs = []; s = 0
    for i in range(1, n + 1):
        if i == n or inv[i] != inv[s]:
            segs.append(("INV" if inv[s] else "ok ", t[s], t[i-1], afr[s], afr[i-1])); s = i
    print(os.path.basename(p)[:19], "crank_t=%s" % ("%.1f" % t[ci] if ci is not None else "none"), "len %.0fs" % (t[-1]-t[0]))
    for sg in segs[:8]:
        print("   %s %7.1f -> %7.1f   afr %.1f..%.1f" % sg)
    if len(segs) > 8: print("   ... %d segments total" % len(segs))
