"""Checks for the restart tune built by build_base.py.
Usage: py -3 tools\\test_base.py tunes\\AMP_base_MSPNPPro_MM0105_1.6.1.msq tunes\\Restart_AMPbase_2026-11-29.msq ..\\projectCfg\\mainController.ini [..\\CurrentTune.msq]"""
import re, sys, xml.etree.ElementTree as ET
OLD, NEW, INI = sys.argv[1:4]; CAR = sys.argv[4] if len(sys.argv) > 4 else None
fails = 0
def check(c, m):
    global fails
    print(("PASS " if c else "FAIL ") + m); fails += (not c)
def consts(p):
    s = open(p, 'rb').read().decode('latin-1'); d = {}
    for m in re.finditer(r'<constant([^>]*)>(.*?)</constant>', s, re.S):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1))); d[a['name']] = (a, m.group(2))
    return s, d
so, co = consts(OLD); sn, cn = consts(NEW)
fix = lambda x: x.replace('Â°', '°')
check(set(co) == set(cn), "same set of %d constants" % len(cn))
try: ET.fromstring(open(NEW, 'rb').read()); ok = True
except Exception: ok = False
check(ok, "XML parses")
check(so.count('\r\n') == sn.count('\r\n') and so.count('\n') == sn.count('\n'), "line endings preserved (%d CRLF)" % sn.count('\r\n'))
raw = open(NEW, 'rb').read()
check(b'\xc2\xb0' not in raw, "degree signs stored as single ISO-8859-1 bytes")
intended = ['crank_timing', 'triggerOffset', 'vvt_max_ang1', 'vvt_min_ang1']
changed = sorted(k for k in cn if fix(cn[k][1]).split() != fix(co[k][1]).split())
check(changed == intended, "only the engine calibrations changed: %s" % changed)
def strip(s):
    for k in intended: s = re.sub(r'(<constant[^>]*\bname="%s"[^>]*>).*?(</constant>)' % k, r'\1\2', s, flags=re.S)
    return s
check(strip(fix(so)) == strip(sn), "every byte outside the four values is AMP's (after the degree-sign fix)")
ini = open(INI, 'rb').read().decode('latin-1')
for k in intended:
    line = re.search(r'^\s*%s\s*=\s*(.*)$' % k, ini, re.M).group(1).split(';')[0]
    f = [x.strip() for x in line.split(',')]; lo, hi = float(f[-3]), float(f[-2]); v = float(cn[k][1])
    check(lo <= v <= hi, "%s = %g within INI limits [%g, %g]" % (k, v, lo, hi))
sig = lambda s: re.search(r'signature="([^"]*)"', s).group(1)
check(sig(sn) == re.search(r'^\s*signature\s*=\s*"([^"]*)"', ini, re.M).group(1), "signature %s matches the INI" % sig(sn))
if CAR:
    sc, cc = consts(CAR)
    check(all(fix(cc[k][1]).split() == fix(cn[k][1]).split() for k in intended), "the four calibrations equal what is in the car now (%s)" % ", ".join("%s %s" % (k, cn[k][1].strip()) for k in intended))
print("\n%d FAIL(S)" % fails if fails else "\nALL CHECKS PASSED")
sys.exit(1 if fails else 0)
