"""Start review: one line block per crank in the datalogs, and per-event misfires from tooth/composite CSVs.

Usage: python3 -I tools/startreview.py LOGS... [--tooth CSV...]

Datalog (.mlg), per crank:
  CLT, MAT, SecL (s since key-on), cranking rpm (median of 60-350 rpm samples), battery at key-on and minimum while cranking,
  sync = time from the first crank sample to the first injection (PW > 0.5 ms),
  catch = time from the first injection to rpm >= 300, in seconds and in 180-deg events at the cranking rpm,
  S1 = time to leave cranking (as tools/startcheck.py), rpm at +0.5 / +1 s after that, flare peak in 8 s,
  AFR and AFR/target at 0.3-1, 1-2, 2-5, 5-10 s after the catch (wideband shifted 3 samples; readings of 7.4 (warming up)
  and 18+ (air) are dropped, '--' when none is left; SecL under 15 is flagged because the wideband may still be warming),
  cam: largest (VVT angle - target) from +0.6 to +5 s after the catch (the angle reads a settling value, 130 then 65,
  for the first ~0.5 s), when it happened, and the largest VVT duty; idle valve duty at the catch.
Tooth CSV, per start found: rpm per 180-deg event from 3 events before the first fire, the change per event
  (event 0 = the fire itself), and misses (change < 0) and weak events (0 to +29) in events 1-12 after the fire.
Read the output with the shared start rules in .claude/skills/tuner-pro-master/SKILL.md (seconds AND events; when the
stumble happens: first second = fuel/spark, 2-4 s = cam)."""
import sys, os, glob, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mlglib


def expand(args):
    out = []
    for a in args:
        out += sorted(glob.glob(a)) if any(ch in a for ch in "*?[") else [a]
    return out


def datalog(p):
    L = mlglib.load(p)
    if len(L['rows']) < 10:
        print("%s: header only (0 rows), skipped" % os.path.basename(p)); return
    have = set(L['names'])
    c = lambda n: mlglib.col(L, n) if n in have else None
    t, r, e, pw, clt, mat, sec, v = c('Time'), c('RPM'), c('Engine'), c('PW'), c('CLT'), c('MAT'), c('SecL'), c('Batt V')
    af, tg, va, vt, vd, iac = c('AFR'), c('AFR 1 Target'), c('VVT angle 1'), c('VVT target 1'), c('VVT duty 1'), c('PWM Idle duty')
    n = len(t); i = 0; name = os.path.basename(p)[:19]
    while i < n - 2:
        if not (int(e[i]) & 2 and (i == 0 or not int(e[i-1]) & 2)):
            i += 1; continue
        s = i
        while s < n and int(e[s]) & 2: s += 1
        jinj = next((k for k in range(i, min(n, s + 1)) if pw[k] > 0.5), None)
        f = next((k for k in range(i, n) if r[k] >= 300 and t[k] - t[i] < 6), None)
        cr = [r[k] for k in range(i, s) if 60 < r[k] < 350]
        crpm = S.median(cr) if cr else 0
        kon = [v[k] for k in range(max(0, i - 40), i) if r[k] == 0]
        head = "%s %7.1f s  CLT %3.0f  MAT %3.0f  SecL %4.0f  crank %3.0f rpm  V key-on %4.1f min %4.1f" % (
            name, t[i], clt[i], mat[i] if mat else 0, sec[i] if sec else 0, crpm, S.median(kon) if kon else 0, min(v[i:s + 1]))
        if s >= n or not int(e[s]) & 4 or f is None or jinj is None:
            print(head + "  NO FIRE"); i = s; continue
        catch = t[f] - t[jinj]
        def at(dt):
            k = next((m for m in range(s, n) if t[m] - t[s] >= dt), n - 1); return r[k]
        w8 = [m for m in range(s, n) if t[m] - t[s] <= 8]
        print(head)
        print("    sync %.2f s | catch %.2f s after the first injection = %.1f events | S1 %.2f s | rpm +0.5 s %4.0f, +1 s %4.0f | flare %4.0f" % (
            t[jinj] - t[i], catch, catch * crpm / 30.0 if crpm else 0, t[s] - t[i], at(0.5), at(1.0), max(r[m] for m in w8)))
        if af and tg:
            out = []
            for a, b in ((0.3, 1), (1, 2), (2, 5), (5, 10)):
                ks = [k + 3 for k in range(f, n - 3) if a <= t[k] - t[f] < b and 7.5 < af[k + 3] < 18]
                if not ks: out.append("%g-%gs --" % (a, b))
                else: out.append("%g-%gs %.1f (%.2f)" % (a, b, S.median(af[k] for k in ks), S.median(af[k] / tg[k] for k in ks)))
            print("    AFR (of target): " + "  ".join(out) + ("   [SecL %.0f: wideband may still be warming]" % sec[i] if sec and sec[i] < 15 else ""))
        if va and vt and vd:
            w5 = [m for m in range(f, n) if t[m] - t[f] <= 5]
            ok = [m for m in w5 if va[m] < 100 and t[m] - t[f] >= 0.6]
            if ok:
                m = max(ok, key=lambda k: va[k] - vt[k])
                print("    cam: max angle-target %+.0f deg at +%.1f s (angle %.0f, target %.0f), max duty %.0f %% | idle valve at catch %.0f %%" % (
                    va[m] - vt[m], t[m] - t[f], va[m], vt[m], max(vd[k] for k in w5), iac[f] if iac else 0))
        i = s


def tooth_rows(p):
    rows = []
    for line in open(p, errors='replace'):
        q = line.strip().split(',')
        try: rows.append([float(x) for x in q])
        except ValueError: pass
    return rows


def segments(rows):
    out, cur = [], []
    for row in rows:
        if row[4] == 0.0: continue
        if row[4] > 600 and cur: out.append(cur); cur = []
        cur.append(row)
    if cur: out.append(cur)
    return out


def events(cap):
    # Miata 99-05: crank teeth (Trigger 0) and cam teeth (Trigger 1); one cam position has a close pair, the other a single
    # tooth. The crank tooth after each single cam tooth anchors the count; 8 crank teeth per 720 deg, so every 2nd tooth
    # is one 180-deg firing event and rpm = 30000 / (ms per 180 deg).
    crank = [x[5] for x in cap if x[2] == 0.0]
    cam = [x[5] for x in cap if x[2] == 1.0]
    pair = set()
    for k in range(len(cam) - 1):
        g = cam[k+1] - cam[k]; gp = cam[k] - cam[k-1] if k > 0 else 1e9; gn = cam[k+2] - cam[k+1] if k + 2 < len(cam) else 1e9
        if g < 0.6 * gp and g < 0.6 * gn: pair.add(k)
    single = [cam[k] for k in range(len(cam)) if k not in pair and (k - 1) not in pair]
    anchors = sorted(set(next((j for j, x in enumerate(crank) if x > sgl), None) for sgl in single) - {None})
    if not anchors: return []
    lab = [None] * len(crank)
    for a, b in zip(anchors, anchors[1:] + [len(crank)]):
        for j in range(a, b): lab[j] = (j - a) % 8
    for j in range(anchors[0]): lab[j] = (j - anchors[0]) % 8
    return [(crank[j+2] - cap[0][5], 30000.0 / (crank[j+2] - crank[j])) for j in range(len(crank) - 2)
            if lab[j] is not None and lab[j] % 2 == 0 and crank[j+2] > crank[j]]


def tooth(p):
    found = 0
    for ci, cap in enumerate(segments(tooth_rows(p))):
        ev = events(cap)
        if len(ev) < 20: continue
        k = 1
        while k < len(ev):
            if ev[k-1][1] < 320 and (k < 2 or ev[k-2][1] < 320) and ev[k][1] - ev[k-1][1] > 120:   # cranking before it, not a glitch while running
                seq = ev[max(0, k - 3):k + 13]; z = min(3, k)
                d = [round(seq[m][1] - seq[m-1][1]) for m in range(1, len(seq))]
                after = d[z:z + 12]
                found += 1
                print("%s  capture %d, fire at %.1f s  rpm %s" % (os.path.basename(p), ci, ev[k][0] / 1000.0, [round(x[1]) for x in seq]))
                print("    change per event from the fire: %s | events 1-12: %d misses, %d weak" % (
                    ", ".join("%+d" % x for x in d[z-1:]), sum(1 for x in after if x < 0), sum(1 for x in after if 0 <= x < 30)))
                k += 40
            else: k += 1
    if not found: print("%s: no start in the capture (it opens with the engine already running, or no fire)" % os.path.basename(p))


if __name__ == '__main__':
    a = sys.argv[1:]
    tt = a[a.index('--tooth') + 1:] if '--tooth' in a else []
    logs = a[:a.index('--tooth')] if '--tooth' in a else a
    for p in expand(logs): datalog(p)
    for p in expand(tt): tooth(p)
