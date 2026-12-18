"""Apply step 64 (B11 cruise VE, second pass) to the tune that is in the car, nothing else.

Usage: python3 -I tools/build_on_car.py CAR.msq OUT.msq

build_tune.py rebuilds from the 11-28 source, so it cannot start from a tune that carries other edits (the 12-18 car tune has a 6500 rpm
limit and 1-2 deg less high-load spark). This applies only the eight step-64 veTable1 cells to the given file, asserting the old values,
and keeps every other byte (set_array keeps each number's decimals, whitespace and CRLF line endings)."""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, 'rb').read().decode('latin-1')

def get_array(name):
    m = re.search(r'<constant[^>]*\bname="%s"[^>]*>(.*?)</constant>' % re.escape(name), t, re.S)
    return [float(x) for x in m.group(1).split()]

def set_array(name, values):
    global t
    rx = re.compile(r'(<constant[^>]*\bname="%s"[^>]*>)(.*?)(</constant>)' % re.escape(name), re.S)
    m = rx.search(t); assert m, name
    body = m.group(2)
    toks = list(re.finditer(r'-?\d+(?:\.\d+)?', body))
    assert len(toks) == len(values), (name, len(toks), len(values))
    out, pos = [], 0
    for tok, v in zip(toks, values):
        dec = len(tok.group().split('.')[1]) if '.' in tok.group() else 0
        out.append(body[pos:tok.start()]); out.append(('%.' + str(dec) + 'f') % v); pos = tok.end()
    out.append(body[pos:])
    t = t[:m.start(2)] + ''.join(out) + t[m.end(2):]

# (row = MAP index, column = rpm index): (old, new). Same cells and values as step 64 in build_tune.py (test_tune.py checks both files).
C64 = {(5, 6): (69.9, 64.4), (6, 5): (69.4, 65.5), (6, 6): (66.1, 61.9), (7, 5): (71.7, 68.0), (7, 6): (71.6, 67.2), (8, 5): (80.4, 75.8), (8, 6): (76.7, 71.6), (8, 7): (84.0, 78.5)}
ve = get_array('veTable1')
for (r, c), (old, new) in C64.items():
    assert abs(ve[r * 16 + c] - old) < 0.05, ((r, c), ve[r * 16 + c], old)
    ve[r * 16 + c] = new
set_array('veTable1', ve)
open(dst, 'wb').write(t.encode('latin-1'))
print("written", dst)
