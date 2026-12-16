"""Build the two full-throttle cam-sweep test files from a built tune (16c): WOT cam targets +3 and -3 deg.
Usage: build_camsweep.py SRC.msq DST_PLUS.msq DST_MINUS.msq   -- changes ONLY vvt_timing1, rows 90 and 100 % baro,
columns 2000-6000 rpm. Everything else is byte-identical to SRC. Test files, not numbered steps: they are for one pull
session each; a step is built only from what the pulls show (tune-change).

Why (the owner 12-16: "evaluate vvt settings, ensure all power is extracted as possible"):
- The full-throttle cam curve is AMP's base 100 kPa row (step 3 moved the axis to % baro, so at 6,000 ft full throttle uses it):
  0 / 24.6 / 26.6 / 25.3 / 22.8 / 17.6 / 11.0 / 0 deg at 1600 / 2000 / 2500 / 3000 / 4000 / 4750 / 5500 / 6000 rpm, 0 above 6000.
  AMP's source for it is not documented. The cam travels about 43 deg (start kicks reach 42.6 on 12-15; FOME's NB2 guide sweeps
  to 44), so the curve uses at most 27 deg of it.
- 12-16 15:26 pulls on 16b: the cam follows the target within -0.5/+0.9 deg from 3000 to 5000 rpm (+0.8 median at 5500, -0.7 at
  6000+), duty 34-40 %: the controller is not the limit; the target is the only thing left to tune.
- rusEFI's default NB2 table (mazda_miata_vvt.cpp, 2017, origin not stated) holds 28-30 deg at full load to 4500 rpm and 11 at 5500;
  AMP's is 19 at 4500 and 11 at 5500. That gap (3500-5000 rpm) is where a sweep is most likely to find power. Unverified until tested.
- Step size 3 deg: the wot-power rule (2-3 deg per change at full throttle). FOME's dyno method uses 5-10 deg ramp runs; on the road,
  on 91 octane with knock retard new (step 59), 3 deg is the safe step. Repeat in the direction that gains.
- Measure (FOME: overlay runs, take the best angle per rpm band): with the VE table unchanged, more air through the engine reads
  leaner on the wideband, so the pullcheck fuel factor per rpm band = airflow relative to the VE model. 12-16 pulls repeat within
  sd 0.4-1.7 % per 500-rpm band (12-14 vs 12-16 bands agree within 1-2 %). rpm/s by gear is the second measure. tools/camsweep.py.
- 1600 column (start, step 51 / B15) and every row below 90 % untouched. +3 capped at 40 deg; -3 floored at 0 (the stop).
- Safety: 16c has knock retard on (step 59) and AFR safety (step 56). More intake advance at 2000-4000 rpm raises effective
  compression (knock risk): abort the session on any knock retard or ping.
"""
import re, sys
src, dst_p, dst_m = sys.argv[1], sys.argv[2], sys.argv[3]
t0 = open(src, 'rb').read().decode('latin-1')
OFFSET, CAP = 3.0, 40.0
ROWS, COLS = (90.0, 100.0), (2000.0, 2500.0, 3000.0, 4000.0, 4750.0, 5500.0, 6000.0)
def get_array(t, name):
    m = re.search(r'<constant[^>]*\bname="%s"[^>]*>(.*?)</constant>' % re.escape(name), t, re.S)
    return [float(x) for x in m.group(1).split()]
def set_array(t, name, values):
    m = re.search(r'(<constant[^>]*\bname="%s"[^>]*>)(.*?)(</constant>)' % re.escape(name), t, re.S)
    body = m.group(2); toks = list(re.finditer(r'-?\d+(?:\.\d+)?', body)); assert len(toks) == len(values)
    out, pos = [], 0
    for tok, v in zip(toks, values):
        dec = len(tok.group().split('.')[1]) if '.' in tok.group() else 0
        out.append(body[pos:tok.start()]); out.append(('%.' + str(dec) + 'f') % v); pos = tok.end()
    out.append(body[pos:]); return t[:m.start(2)] + ''.join(out) + t[m.end(2):]
vt = get_array(t0, 'vvt_timing1'); rpm = get_array(t0, 'vvt_timing_rpm'); load = get_array(t0, 'vvt_timing_load')
assert rpm == [1600.0, 2000.0, 2500.0, 3000.0, 4000.0, 4750.0, 5500.0, 6000.0], rpm
assert load == [20.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0], load
assert [vt[7 * 8 + j] for j in range(8)] == [0.0, 24.6, 26.6, 25.3, 22.8, 17.6, 11.0, 0.0], 'source is not the 16c cam table'
for dst, sign in ((dst_p, 1), (dst_m, -1)):
    v = list(vt)
    for r_ in ROWS:
        for c_ in COLS:
            i = load.index(r_) * 8 + rpm.index(c_)
            v[i] = round(min(CAP, max(0.0, v[i] + sign * OFFSET)), 1)
    open(dst, 'wb').write(set_array(t0, 'vvt_timing1', v).encode('latin-1')); print("written", dst)
