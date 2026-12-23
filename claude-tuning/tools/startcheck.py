"""Start gate: every crank in the given logs against the start criteria in BUGS.md. Usage: python3 tools/startcheck.py LOGS...
Exit code 1 if any start fails. Criteria (all must hold):
 S1 fires within 1.0 s of cranking   S2 no stall in the first 3 s after the fire   S3 rpm never below 400 after the switch to run
 S4 rpm at +1 s is 850 or more        S5 flare peak under 1600 rpm hot (CLT 150 F+), 2200 cold                  S6 lost sync count does not rise
Cranks with no fire (starter released early) are listed as NOFIRE and not scored."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib
bad = 0
for a in sys.argv[1:]:
    for p in (sorted(glob.glob(a)) if any(ch in a for ch in "*?[") else [a]):
        L = mlglib.load(p)
        if len(L['rows']) < 10: continue
        c = lambda n: mlglib.col(L, n); t, r, e, clt = c('Time'), c('RPM'), c('Engine'), c('CLT')
        try: ls = c('Lost sync count')
        except Exception: ls = None
        n = len(t); i = 0
        while i < n - 2:
            if int(e[i]) & 2 and (i == 0 or not int(e[i-1]) & 2):
                j = i
                while j < n and int(e[j]) & 2: j += 1
                if j >= n or not int(e[j]) & 4:
                    print("%s %7.1f s CLT %3.0f  NOFIRE (cranked %.1f s)" % (os.path.basename(p)[:19], t[i], clt[i], (t[min(j, n-1)] - t[i]))); i = j; continue
                w = [m for m in range(j, n) if t[m] - t[j] <= 3.0]
                p1 = [r[m] for m in range(j, n) if 0.9 <= t[m] - t[j] <= 1.1]
                f = []
                if t[j] - t[i] > 1.0: f.append("S1 slow fire %.2fs" % (t[j] - t[i]))
                # a cam/crank sync drop logs rpm 0 for a sample while the engine still turns (12-23, 38.1 s: 1883 -> 0 -> 1726): a stall is rpm 0 with no reading above 600 within 0.3 s after it
                z = [m for m in w if r[m] == 0]
                if any(not any(r[k] > 600 for k in range(m, n) if t[k] - t[m] <= 0.3) for m in z): f.append("S2 STALL")
                elif z: f.append("S2 rpm signal drop, engine kept running")
                if any(0 < r[m] < 400 for m in w if t[m] - t[j] > 0.1): f.append("S3 dip %.0f" % min(r[m] for m in w if r[m] > 0 and t[m] - t[j] > 0.1))
                if p1 and sum(p1) / len(p1) < 850: f.append("S4 rpm@1s %.0f" % (sum(p1) / len(p1)))
                if max(r[m] for m in w) >= (1600 if clt[i] >= 150 else 2200): f.append("S5 flare %.0f" % max(r[m] for m in w))
                if ls and max(ls[m] for m in w) > ls[i]: f.append("S6 lost sync")
                bad += bool(f)
                print("%s %7.1f s CLT %3.0f  fire %.2fs first %4.0f  %s" % (os.path.basename(p)[:19], t[i], clt[i], t[j] - t[i], r[j], "PASS" if not f else "FAIL " + "; ".join(f)))
                i = j
            else: i += 1
print("\n%d start(s) FAILED" % bad if bad else "\nALL STARTS PASS"); sys.exit(1 if bad else 0)
