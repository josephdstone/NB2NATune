import sys, glob, os, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlglib
base = sys.argv[1]   # folder that holds .mlg logs
rows_out = []
for p in sorted(glob.glob(os.path.join(base, "*.mlg"))):
    L = mlglib.load(p)
    if len(L['rows']) < 10: continue
    c = lambda n: mlglib.col(L, n)
    t, rpm, bv, clt, eng, pw, spk, afr = c("Time"), c("RPM"), c("Batt V"), c("CLT"), c("Engine"), c("PW"), c("SPK: Spark Advance"), c("AFR")
    n = len(t); i = 0
    while i < n:
        e = int(eng[i])
        if (e & 2) and (i == 0 or not (int(eng[i-1]) & 2)):
            j = i
            while j < n and (int(eng[j]) & 2): j += 1          # crank bit set
            pre = [bv[k] for k in range(max(0, i-12), i)]
            rest = S.median(pre) if pre else float('nan')
            seg = list(range(i, j))
            crank_rpm = [rpm[k] for k in seg if rpm[k] > 0]
            if crank_rpm:
                # first 85% of crank window so the spin-up after fire is excluded
                m = max(1, int(len(seg) * 0.85))
                cr = [rpm[k] for k in seg[:m] if rpm[k] > 0]
                rows_out.append(dict(file=os.path.basename(p)[:19], t=t[i], clt=clt[i], rest=rest,
                    vmin=min(bv[k] for k in seg), cr_med=S.median(cr), cr_min=min(cr), dur=t[min(j, n-1)] - t[i],
                    pw=max(pw[k] for k in seg), spk=S.median(spk[k] for k in seg), eng_after=int(eng[min(j,n-1)])))
            i = j
        else:
            i += 1
print(f"{'log':19s} {'t':>6s} {'CLT':>4s} {'rest V':>6s} {'min V':>5s} {'sag':>4s} {'crk rpm med/min':>15s} {'crank s':>7s} {'PW max':>6s} {'spk':>4s}")
for r in rows_out:
    print(f"{r['file']:19s} {r['t']:6.1f} {r['clt']:4.0f} {r['rest']:6.1f} {r['vmin']:5.1f} {r['rest']-r['vmin']:4.1f} {r['cr_med']:7.0f}/{r['cr_min']:<7.0f} {r['dur']:7.2f} {r['pw']:6.1f} {r['spk']:4.0f}")
