"""Per-cell VE residual for one drive log, bilinear-weighted, on the CURRENT build's VE table.
Usage: vedrive.py LOG.mlg TUNE.msq [t_min] -> prints a cell table (kPa rows x rpm cols): median mixture factor and n.
Mixture factor = measured AFR / AFR target x EGO/100 (>1 lean), wideband lagged 3 samples. Excludes accel enrichment,
fast throttle moves, wideband junk, decel (TPS<3 or MAP<45)."""
import sys, re, os, collections, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib
log, tune = sys.argv[1], sys.argv[2]; tmin = float(sys.argv[3]) if len(sys.argv) > 3 else 110.0
s = open(tune, encoding='latin1').read()
arr = lambda n: [float(x) for x in re.search(r'name="%s"[^>]*>(.*?)</constant>' % n, s, re.S).group(1).split()]
fr, fm = arr('frpm_table1'), arr('fmap_table1')
def br(b, v):
    if v <= b[0]: return (0, 0, 1.0)
    if v >= b[-1]: return (len(b)-1, len(b)-1, 1.0)
    for i in range(len(b)-1):
        if b[i] <= v <= b[i+1]: return (i, i+1, 1 - (v-b[i])/(b[i+1]-b[i]))
L = mlglib.load(log); c = lambda q: mlglib.col(L, q)
t, r, mp, tp, afr, tg, eg, ae, tpd = [c(q) for q in ('Time','RPM','MAP','TPS','AFR','AFR 1 Target','EGO cor1','Fuel: Accel enrich','TPSdot')]
W = collections.defaultdict(float); F = collections.defaultdict(float); N = collections.defaultdict(int); samples = []
for i in range(len(t) - 3):
    if t[i] < tmin or mp[i] < 45 or tp[i] < 3 or ae[i] > 100.5 or abs(tpd[i]) > 40 or tg[i] <= 0: continue
    a = afr[i+3]
    if not (9 < a < 19): continue
    f = a / tg[i] * eg[i] / 100.0; samples.append((r[i], mp[i], f))
    r0, r1, wr = br(fm, mp[i]); c0, c1, wc = br(fr, r[i])
    for rr, cc, w in ((r0,c0,wr*wc),(r0,c1,wr*(1-wc)),(r1,c0,(1-wr)*wc),(r1,c1,(1-wr)*(1-wc))):
        if w > 0: W[(rr,cc)] += w; F[(rr,cc)] += w*f; 
    N[(br(fm, mp[i])[0] if br(fm, mp[i])[2] >= .5 else br(fm, mp[i])[1], br(fr, r[i])[0] if br(fr, r[i])[2] >= .5 else br(fr, r[i])[1])] += 1
print("samples", len(samples), "median %.3f" % S.median(f for _, _, f in samples))
print("rpm cols:", fr); print("kPa rows:", fm)
print("cell (kPa, rpm): weighted mixture factor, nearest-cell n")
for rr in range(len(fm)):
    row = []
    for cc in range(len(fr)):
        if N[(rr, cc)] >= 6 and W[(rr, cc)] > 3: row.append("%5.2f/%-3d" % (F[(rr, cc)] / W[(rr, cc)], N[(rr, cc)]))
        else: row.append("    -    ")
    if any(x.strip() != '-' for x in row): print("%4.0f " % fm[rr] + " ".join(row))
