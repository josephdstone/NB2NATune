"""Build the 97-octane variant: the 91-octane build (build_tune.py output) plus more spark in the knock-limited cells only.
Usage: build_97.py SRC_91.msq DST_97.msq   -- changes ONLY advanceTable1; everything else is byte-identical."""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, 'rb').read().decode('latin-1')
def get_array(name):
    m = re.search(r'<constant[^>]*\bname="%s"[^>]*>(.*?)</constant>' % re.escape(name), t, re.S)
    return [float(x) for x in m.group(1).split()]
def set_array(name, values):
    global t
    m = re.search(r'(<constant[^>]*\bname="%s"[^>]*>)(.*?)(</constant>)' % re.escape(name), t, re.S)
    body = m.group(2); toks = list(re.finditer(r'-?\d+(?:\.\d+)?', body)); assert len(toks) == len(values)
    out, pos = [], 0
    for tok, v in zip(toks, values):
        dec = len(tok.group().split('.')[1]) if '.' in tok.group() else 0
        out.append(body[pos:tok.start()]); out.append(('%.' + str(dec) + 'f') % v); pos = tok.end()
    out.append(body[pos:]); t = t[:m.start(2)] + ''.join(out) + t[m.end(2):]
adv = get_array('advanceTable1'); sr = get_array('srpm_table1'); sm = get_array('smap_table1')
# 97 octane (about 6 points over the 91 the tune was built for): more advance only where load makes knock the limit.
# Rows 60-80 kPa (80 kPa = full throttle at 6,000 ft), 2000 rpm and up. Idle, cruise (<=55 kPa), cold and low-rpm cells untouched.
# Additions: 60 kPa +1.0, 65 +1.5, 70 +2.0, 75 +2.5, 80 +3.0 (2000 rpm column: half of that).
# Then each row is held 0.2 deg below the row above (advance still falls as load rises), and nothing exceeds 34.0 deg.
orig = list(adv)
add = {60.0: 1.0, 65.0: 1.5, 70.0: 2.0, 75.0: 2.5, 80.0: 3.0}
for kpa, a in add.items():
    r = sm.index(kpa)
    for j, rpm in enumerate(sr):
        if rpm < 2000.0: continue
        adv[r*16 + j] += a * (0.5 if rpm == 2000.0 else 1.0)
for kpa in (60.0, 65.0, 70.0, 75.0, 80.0):
    r = sm.index(kpa); rup = r - 1
    for j, rpm in enumerate(sr):
        if rpm < 2000.0: continue
        adv[r*16 + j] = max(orig[r*16 + j], round(min(adv[r*16 + j], adv[rup*16 + j] - 0.2, 34.0), 1))   # never below the 91 value
set_array('advanceTable1', adv)
open(dst, 'wb').write(t.encode('latin-1')); print("written", dst)
