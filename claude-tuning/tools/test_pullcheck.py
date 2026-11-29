"""Synthetic pull: the engine's true VE differs from the table by known amounts; the analyser must recover them."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pullcheck import analyse, report, tune_tables
ve, frpm, fmap = tune_tables(sys.argv[1])
random.seed(1)
def true_err(rpm):            # true VE / table VE
    if 3700 <= rpm <= 4900: return 1.06      # table 6% lean here
    if rpm >= 6000: return 0.95              # table 5% rich up top
    return 1.00
fails = 0
for lag_ok in (True,):
    samples = []; t = 0.0
    # idle, tip-in, 2000->7000 rpm over 8 s at 81 kPa, then lift
    for i in range(15): samples.append(dict(t=t, rpm=950, map=45, tps=0, afr=14.5, tgt=14.5, ego=100, ae=100, wue=100)); t += 1/15
    n = 120
    for i in range(n):
        rpm = 2000 + 5000 * i / (n-1)
        ae = 140 if i < 4 else 100
        samples.append(dict(t=t, rpm=rpm, map=81.0, tps=100, afr=None, tgt=12.8, ego=100, ae=ae, wue=100)); t += 1/15
    for i in range(10): samples.append(dict(t=t, rpm=3000, map=30, tps=0, afr=None, tgt=14.7, ego=100, ae=100, wue=100)); t += 1/15
    # wideband reads the mixture LAG samples later, with +-0.05 AFR noise
    for i, s in enumerate(samples):
        src = samples[max(0, i-3)]
        s['afr'] = src['tgt'] * true_err(src['rpm']) + random.uniform(-0.05, 0.05) if src['tps'] > 0 else src['tgt']
    res = report(analyse(samples, frpm, fmap), ve, frpm, fmap, minw=1.0)
    for m, r, w, f, cur, new in res:
        # cells whose neighbouring rpm span crosses a step in the true error see a blend; the rest must be exact
        exp = {2000: 1.0, 2600: 1.0, 4300: 1.06, 6500: 0.95, 7000: 0.95}.get(r)
        ok = exp is None or abs(f - exp) < 0.015
        if not ok: fails += 1
        print("%s MAP %3.0f rpm %5.0f weight %4.1f factor %.3f expected %s  VE %5.1f -> %5.1f" % ("PASS" if ok else "FAIL", m, r, w, f, "%.3f" % exp if exp else "blend", cur, new))
    flagged = {r for m, r, w, f, cur, new in res if f > 1.02}
    ok = flagged == {3700, 4300, 4900}
    print(("PASS" if ok else "FAIL") + " exactly the lean cells (3700-4900 rpm) flagged for more fuel: %s" % sorted(flagged)); fails += not ok
    rich = {r for m, r, w, f, cur, new in res if f < 0.98}
    ok = rich == {6000, 6500, 7000}
    print(("PASS" if ok else "FAIL") + " exactly the rich cells (6000-7000 rpm) flagged for less fuel: %s" % sorted(rich)); fails += not ok
    ok = all(abs(new / cur - 1) <= 0.1001 for m, r, w, f, cur, new in res)
    print(("PASS" if ok else "FAIL") + " no single correction exceeds 10%"); fails += not ok
    ok = all(r >= 2000 for m, r, w, f, cur, new in res)
    print(("PASS" if ok else "FAIL") + " idle and the first 0.5 s of the tip-in (accel enrichment) were excluded"); fails += not ok
print("ALL PASSED" if not fails else "%d FAILED" % fails)
