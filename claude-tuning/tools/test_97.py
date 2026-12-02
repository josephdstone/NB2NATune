"""test_97.py TUNE91 TUNE97: the 97-octane file differs from the 91 file in advanceTable1 only, only upward, only in knock-limited cells."""
import re, sys
a = open(sys.argv[1], 'rb').read().decode('latin-1'); b = open(sys.argv[2], 'rb').read().decode('latin-1')
def arr(t, n):
    m = re.search(r'<constant[^>]*\bname="%s"[^>]*>(.*?)</constant>' % n, t, re.S); return [float(x) for x in m.group(1).split()]
fails = 0
def check(c, m):
    global fails; print(("PASS " if c else "FAIL ") + m); fails += (not c)
strip = lambda t: re.sub(r'(<constant[^>]*\bname="advanceTable1"[^>]*>).*?(</constant>)', r'\1\2', t, flags=re.S)
check(strip(a) == strip(b), "every byte outside advanceTable1 is identical to the 91-octane file")
x, y = arr(a, 'advanceTable1'), arr(b, 'advanceTable1'); sr, sm = arr(b, 'srpm_table1'), arr(b, 'smap_table1')
d = [i for i in range(256) if abs(x[i] - y[i]) > 1e-9]
check(len(d) > 20 and all(y[i] > x[i] for i in d), "%d cells changed, all raised" % len(d))
check(all(60.0 <= sm[i // 16] <= 80.0 and sr[i % 16] >= 2000.0 for i in d), "changes only in the 60-80 kPa rows at 2000 rpm and up (idle, cruise, cold, low rpm untouched)")
check(max(y[i] - x[i] for i in d) <= 3.0 and max(y[i] for i in d) <= 34.0 + 1e-9, "no cell raised more than 3.0 deg (max %.1f) and none above 34.0 deg" % max(y[i] - x[i] for i in d))
r80 = sm.index(80.0); r75 = sm.index(75.0); r70 = sm.index(70.0)
check(all(y[r80*16 + j] <= y[r75*16 + j] - 0.2 + 1e-9 and y[r75*16 + j] <= y[r70*16 + j] - 0.2 + 1e-9 for j in range(5, 16)), "advance still falls with load: 80 < 75 < 70 kPa at 2600 rpm and up")
print("\n%d FAIL(S)" % fails if fails else "\nALL CHECKS PASSED")
