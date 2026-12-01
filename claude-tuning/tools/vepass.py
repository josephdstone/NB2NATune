import sys, re, collections, statistics as S
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib
D = '/home/user/nb2natune/DataLogs/'
s = open('/home/user/nb2natune/CurrentTune.msq', encoding='latin1').read()
arr = lambda n: [float(x) for x in re.search(r'name="%s"[^>]*>(.*?)</constant>' % n, s, re.S).group(1).split()]
ve, fr, fm = arr('veTable1'), arr('frpm_table1'), arr('fmap_table1')
src = open('/home/user/nb2natune/claude-tuning/tunes/source_CurrentTune_2026-11-28_1625.msq', encoding='latin1').read()
ve0 = [float(x) for x in re.search(r'name="veTable1"[^>]*>(.*?)</constant>', src, re.S).group(1).split()]
def br(b, v):
    if v <= b[0]: return 0, 0, 1.0
    if v >= b[-1]: return len(b)-1, len(b)-1, 1.0
    for i in range(len(b)-1):
        if b[i] <= v <= b[i+1]: return i, i+1, 1 - (v-b[i])/(b[i+1]-b[i])
def cells(name, t_lo, t_hi):
    L = mlglib.load(D + name + '.mlg'); c = lambda q: mlglib.col(L, q)
    t, rpm, mp, tps, afr, tgt, ego, ae, wue, clt = [c(x) for x in ['Time','RPM','MAP','TPS','AFR','AFR 1 Target','EGO cor1','Fuel: Accel enrich','Fuel: Warmup cor','CLT']]
    W = collections.defaultdict(float); F = collections.defaultdict(float); allf = []
    for i in range(len(t)-3):
        if t[i] != t[i] or not (t_lo <= t[i] < t_hi) or mp[i] < 60 or not (1300 < rpm[i] < 4200) or tps[i] < 5 or ae[i] != 100 or wue[i] > 101: continue
        a = afr[i+3]
        if not (9 < a < 19 and abs(a-7.4) > 0.06): continue
        f = a / tgt[i] * ego[i] / 100; allf.append(f)
        r0, r1, wr = br(fm, mp[i]); c0, c1, wc = br(fr, rpm[i])
        for r, cc, w in ((r0,c0,wr*wc),(r0,c1,wr*(1-wc)),(r1,c0,(1-wr)*wc),(r1,c1,(1-wr)*(1-wc))):
            if w > 0: W[(r,cc)] += w; F[(r,cc)] += w*f
    return {k: (W[k], F[k]/W[k]) for k in W}, allf
d12, a12 = cells('2026-11-29_12.11.55', 0, 1e9)
print('12:11 drive (old VE): loaded n=%d factor %.3f' % (len(a12), S.median(a12)))
# step-12 ratio per cell from the source table to the car's table
res = {}
print('cell (kPa, rpm): weight, factor on old VE, step-12 ratio, residual now')
for (r, cc), (w, f) in sorted(d12.items()):
    if w < 3: continue
    ratio = ve[r*16+cc] / ve0[r*16+cc]
    res[(r, cc)] = f / ratio
    print('  %4.0f %5.0f  w %5.1f  f %.3f  x%.3f  residual %.3f' % (fm[r], fr[cc], w, f, ratio, f/ratio))
d26, a26 = cells('2026-11-29_12.26.34', 43, 1e9); d32, a32 = cells('2026-11-29_12.32.29', 0, 1e9)
print('after step 12 was loaded: 12:26 (>43 s) n=%d factor %.3f; 12:32 n=%d factor %.3f (blips only)' % (len(a26), S.median(a26), len(a32), S.median(a32)))
pred = [f / (ve[0]*0+1) for f in []]
# predicted blip residual from the 12:11 per-cell residuals
for lab, d in (('12:26', d26), ('12:32', d32)):
    num = den = 0
    for k, (w, f) in d.items():
        if k in res: num += w * res[k]; den += w
    print('  %s: measured weighted factor %.3f vs predicted from the drive %.3f (weight %.0f)' % (lab, sum(w*f for w,f in d.values())/sum(w for w,f in d.values()), num/den if den else float('nan'), den))
