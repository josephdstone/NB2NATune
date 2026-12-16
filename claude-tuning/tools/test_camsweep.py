"""test_camsweep.py BASE.msq PLUS.msq MINUS.msq LOG.mlg: the cam-sweep files change only the WOT cam rows by +/-3 deg,
and camsweep.py labels pulls by offset and finds a planted 2 % airflow gain."""
import re, sys, os, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camsweep as CS
base_p, plus_p, minus_p, log_p = sys.argv[1:5]
fails = 0
def check(c, m):
    global fails; print(("PASS " if c else "FAIL ") + m); fails += (not c)
rd = lambda p: open(p, 'rb').read().decode('latin-1')
strip = lambda t: re.sub(r'(<constant[^>]*\bname="vvt_timing1"[^>]*>).*?(</constant>)', r'\1\2', t, flags=re.S)
tab, rpmb, loadb = CS.tune_cam(base_p)
for p, sign in ((plus_p, 1), (minus_p, -1)):
    nm = os.path.basename(p)
    check(strip(rd(p)) == strip(rd(base_p)), "%s: every byte outside vvt_timing1 identical to the base tune (encoding, CRLF, all other settings)" % nm)
    v = CS.tune_cam(p)[0]
    d = [i for i in range(64) if abs(v[i] - tab[i]) > 1e-9]
    check(all(loadb[i // 8] in (90.0, 100.0) and rpmb[i % 8] >= 2000.0 for i in d), "%s: changes only in the 90/100 %% baro rows at 2000-6000 rpm (%d cells)" % (nm, len(d)))
    check(all(abs(v[i] - min(40.0, max(0.0, tab[i] + sign * 3.0))) < 1e-9 for i in range(64) if loadb[i // 8] in (90.0, 100.0) and rpmb[i % 8] >= 2000.0),
          "%s: each WOT cell = base %+d deg (floor 0, cap 40)" % (nm, 3 * sign))
    check(all(v[r * 8] == tab[r * 8] for r in range(8)), "%s: 1600 rpm column (start, step 51) untouched" % nm)
c = CS.load_log(log_p)
P0 = CS.pulls(c, tab, rpmb, loadb)
check(len(P0) >= 8 and all(q['offset'] == 0 for q in P0), "12-16 drive on 16b: %d full-throttle pulls, all labelled offset +0" % len(P0))
S0 = CS.summarise(P0)
mid = [st.median(S0[b][0]['air']) for b in (3500, 4000, 4500, 5000, 5500) if b in S0 and S0[b][0]['air']]
check(len(mid) == 5 and all(0.97 <= x <= 1.03 for x in mid), "12-16 airflow factor at 3500-5500 rpm within 0.97-1.03: %s" % [round(x, 3) for x in mid])
c3 = dict(c); c3['vtg'] = [x + 3.0 for x in c['vtg']]; c3['vang'] = [x + 3.0 for x in c['vang']]; c3['afr'] = [x * 1.02 for x in c['afr']]
P3 = CS.pulls(c3, tab, rpmb, loadb)
check(all(q['offset'] == 3 for q in P3), "planted case (cam +3, wideband 2 % leaner): every pull labelled offset +3")
V = CS.verdicts(CS.summarise(P0 + P3))
vb = [V[b] for b in (3500, 4000, 4500, 5000) if b in V]
check(len(vb) == 4 and all(o == 3 and 1.5 <= g <= 2.5 for o, g in vb), "planted case: verdict at 3500-5000 rpm is offset +3 with 1.5-2.5 %% more air: %s" % vb)
print("\n%d FAIL(S)" % fails if fails else "\nALL CHECKS PASSED")
