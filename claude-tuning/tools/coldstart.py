r"""Start and warm-up analysis per log: crank, flare, ASE phases, warm-up idle fuel factor per CLT band, tip-ins, battery.
Usage: py -3 tools\coldstart.py LOGS...   (wildcards are expanded by the script; the WUE curve below must match the tune that ran)
Factor = measured AFR / target x EGO / 100: above 1 is lean (needs more fuel), below 1 is rich."""
import sys, os, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib, glob as _glob
LAG = 3
def interp(xs, ys, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs)-1):
        if xs[i] <= x <= xs[i+1]: return ys[i] + (ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])
TT = [-40, -20, 0, 18, 35.2, 60, 100.5, 136, 158, 171.6]; WUE = [172, 168, 162, 155, 148, 130, 109, 105, 102, 100]
bands = {}
for p in [h for a in sys.argv[1:] for h in (sorted(_glob.glob(a)) if any(ch in a for ch in "*?[") else [a])]:
    L = mlglib.load(p); c = lambda n: mlglib.col(L, n)
    t, rpm, mp, tps, afr, tgt, ego, wue, ae, eng, clt, tdot, bv, idtg = [c(x) for x in ['Time','RPM','MAP','TPS','AFR','AFR 1 Target','EGO cor1','Fuel: Warmup cor','Fuel: Accel enrich','Engine','CLT','TPSdot','Batt V','Closed loop idle target RPM']]
    n = len(t); ok = lambda a: abs(a-7.4) > 0.06 and 9 < a < 19
    ci = next(i for i in range(n) if int(eng[i]) & 2)
    fi = next(i for i in range(ci, n) if rpm[i] > 400 and not int(eng[i]) & 2)
    ae_end = next((i for i in range(fi, n) if not int(eng[i]) & 4), None)
    pk = max(range(fi, fi+75), key=lambda i: rpm[i])
    name = os.path.basename(p)[:19]
    print("\n== %s  CLT at start %.0f F" % (name, clt[ci]))
    print("crank %.2f s (key-on %.0f s before), fire at t=%.2f, flare peak %.0f rpm %.1f s after firing" % (t[fi]-t[ci], t[ci], t[fi], rpm[pk], t[pk]-t[fi]))
    print("ASE: logged warm-up cor at fire %.0f%% (WUE curve %.0f%% -> ASE %.0f%%), ASE ended %.1f s after firing" % (wue[fi+1], interp(TT, WUE, clt[fi]), wue[fi+1]-interp(TT, WUE, clt[fi]), t[ae_end]-t[fi]))
    def seg(a, b, label):
        xs = [afr[i+LAG] / tgt[i] for i in range(n-LAG) if a <= t[i]-t[fi] < b and ok(afr[i+LAG])]
        ra = [afr[i+LAG] for i in range(n-LAG) if a <= t[i]-t[fi] < b and ok(afr[i+LAG])]
        rr = [rpm[i]-idtg[i] for i in range(n) if a <= t[i]-t[fi] < b and idtg[i] > 0]
        print("   %-26s AFR median %.1f (min %.1f max %.1f)  measured/target %.3f   rpm-target median %+.0f" % (label, S.median(ra), min(ra), max(ra), S.median(xs), S.median(rr) if rr else float('nan')))
    ae_s = t[ae_end]-t[fi]
    seg(0.3, 2.0, "0.3-2 s after firing"); seg(2.0, ae_s-1.5, "2 s to 1.5 s before ASE end"); seg(ae_s-1.5, ae_s+1.5, "ASE end +-1.5 s"); seg(ae_s+1.5, ae_s+8, "ASE end +1.5 to +8 s")
    # steady warm-up idle after ASE: fuel factor per CLT band (EGO divided out)
    for i in range(8, n-LAG):
        if ae_end is None or i < ae_end + 30: continue
        if tps[i] > 1 or ae[i] != 100 or int(eng[i]) & 4 or not ok(afr[i+LAG]) or rpm[i] < 600: continue
        w = range(i-8, i+LAG+1)
        if max(rpm[k] for k in w)-min(rpm[k] for k in w) > 120 or max(mp[k] for k in w)-min(mp[k] for k in w) > 4: continue
        f = afr[i+LAG]/tgt[i]*ego[i]/100.0
        b = int(clt[i]//10*10); bands.setdefault(b, []).append((f, wue[i], name))
    # tip-ins
    evs = []; i = 0
    while i < n-12:
        if tdot[i] > 100 and (i == 0 or tdot[i-1] <= 100):
            win = [afr[k+LAG] for k in range(i, min(n-LAG, i+8)) if ok(afr[k+LAG])]
            evs.append((t[i], clt[i], max(tps[i:i+4]), rpm[i], max(win) if win else 0, min(tgt[i:i+8]), max(ae[i:i+4])))
            i += 6
        else: i += 1
    print("   tip-ins (TPSdot>100): t, CLT, peak TPS, rpm, leanest AFR in 0.5 s, target, peak accel enrich %")
    for e in evs: print("     %6.1f %4.0f %5.0f %5.0f   %5.1f  %4.1f  %4.0f" % e)
    print("   battery: key-on %.1f V, max before crank %.1f V, min during crank %.1f V, running median %.1f V" % (bv[0], max(bv[:ci]), min(bv[ci:fi+1]), S.median(bv[fi+150:])))
print("\nwarm-up idle, fuel factor needed (measured/target x EGO), steady closed throttle, after ASE:")
for b in sorted(bands):
    v = bands[b]; f = [x[0] for x in v]
    print("  CLT %3d-%3d F  n=%4d  factor median %.3f  IQR %.3f  logs %s  WUE used %.0f-%.0f%%" % (b, b+9, len(f), S.median(f), sorted(f)[3*len(f)//4]-sorted(f)[len(f)//4], sorted(set(x[2][11:16] for x in v)), min(x[1] for x in v), max(x[1] for x in v)))
