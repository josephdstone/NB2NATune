"""Checks for the gauge file gauge/S-MS3-NB2.TRI (built by tools/build_tri.py).

Usage (from claude-tuning): python3 -I tools/test_tri.py gauge/base/S-MS3.TRI gauge/S-MS3-NB2.TRI \
    tunes/NB2_tune_2026-12-19b_steps14-41+44-62+64-72.msq ../projectCfg/mainController.ini "../DataLogs/2026-12-1[6-9]*.mlg"

What this can and cannot show: it checks the file's structure against the CANchecked manual, that
every new row decodes synthetic frames to the numbers TunerStudio shows, that scales and bit masks
match the MS3 1.6.1 INI, that every row's CAN group is switched on in tune 19b, and that the
status bits behave in the real logs. It cannot show that the ECU really sends these bytes at these
positions: the byte positions come from the MegaSquirt CAN broadcast document (2016) and must be
compared with TunerStudio on the car (see BUGS.md).
"""
import glob
import hashlib
import re
import sys

sys.path.insert(0, 'tools')
import mlglib  # noqa: E402

base_p, new_p, tune_p, ini_p, log_glob = sys.argv[1:6]
PASS = FAIL = 0


def check(ok, msg):
    global PASS, FAIL
    if ok:
        PASS += 1
        print('PASS', msg)
    else:
        FAIL += 1
        print('FAIL', msg)


base = open(base_p, 'rb').read()
new = open(new_p, 'rb').read()
brows = base.decode('ascii').split('\n')[:-1]
nrows = new.decode('ascii').split('\n')[:-1]
cols = [r.split(';') for r in nrows]

# ---- file structure --------------------------------------------------------------------------
check(hashlib.sha256(base).hexdigest() == 'ccdb004d9c9b1738487bb4003c5ecf1dfb1951f95ea0cd69056799d49d67a5dd',
      'base is CANchecked S-MS3.TRI as downloaded (sha256)')
check(len(brows) == 56 and len(nrows) == 69, 'base has 56 rows, the new file 69 (13 appended)')
_spd_old = b'0;61A;0;0;2;1;0;0;1;Speed;0.1;0;0;0;0;0;0;0;-1;250;255;0;0;0;0;3;\n'
_spd_new = b'0;61A;0;0;2;1;0;0;1;Speed;0.22369;0;0;0;0;0;0;0;-1;250;255;0;0;0;0;0;\n'
check(base.count(_spd_old) == 1 and new.startswith(base.replace(_spd_old, _spd_new)) and _spd_new in new and _spd_old not in new,
      'the first 56 rows are byte-identical to the base except the Speed row (initCalc 0.1 -> 0.22369 = mph, sensor type 3 -> 0), page positions keep')
check(b'\r' not in new and new.endswith(b'\n') and all(b < 128 for b in new), 'LF line ends, ASCII, final newline')
check(all(len(c) == 27 and c[26] == '' for c in cols), 'every row has 26 data columns and a trailing semicolon')
check(all(c[0] == '0' and c[2] == '0' for c in cols[56:]), 'new rows: header 0, big-endian')
names = [c[9] for c in cols[56:]]
check(all(len(n) <= 15 and re.fullmatch(r'[A-Za-z0-9 ]+', n) for n in names), 'names are at most 15 characters, no special characters')
check(len(set(names)) == len(names) and not set(names) & {c[9] for c in cols[:56]}, 'new names are unique and not already in the base')
check(all(int(c[3]) + int(c[4]) <= 8 and int(c[4]) in (1, 2, 4) for c in cols[56:]), 'every field fits inside the 8-byte frame (length 1, 2 or 4)')
check(all(c[5] in ('0', '1') and c[25] == '0' for c in cols[56:]), 'signedness flag is 0/1 and sensor type is 0 (no unit conversion) on all new rows')
check(all(int(c[6]) == (int(c[7]).bit_length() - 1 if int(c[7]) else 0) and (int(c[7]) & (int(c[7]) - 1)) == 0
          for c in cols[56:]), 'mask is 0 or a single bit and shift is that bit')

# ---- a small decoder, the formula of the manual (Table 1, col 11) ----------------------------------
def decode(row, frame):
    c = row
    b, ln, uns, shift, mask = int(c[3]), int(c[4]), c[5] == '1', int(c[6]), int(c[7])
    raw = int.from_bytes(bytes(frame[b:b + ln]), 'big')
    if not uns and raw >= 1 << (8 * ln - 1):
        raw -= 1 << (8 * ln)
    if mask:
        raw &= mask
    return (raw >> shift) * float(c[10]) + float(c[11])


R = {c[9]: c for c in cols}


def put(f, byte, ln, value):
    f = list(f)
    f[byte:byte + ln] = list((value & ((1 << (8 * ln)) - 1)).to_bytes(ln, 'big'))
    return f


def near(a, b, tol=1e-9):
    return abs(a - b) <= tol


# AFR: the MS3 sends AFR x 10; the owner's photo had raw 181 (TunerStudio 18.1)
check(near(decode(R['AFR'], put([0] * 8, 0, 1, 181)), 18.1), 'AFR: raw 181 -> 18.1, the number TunerStudio shows')
check(near(decode(R['AFR Target'], put([0] * 8, 4, 1, 147)), 14.7), 'AFR Target: raw 147 -> 14.7')
check(R['AFR'][1] == '60F' and R['AFR'][25] == '0' and cols[9][9] == 'Lambda1' and cols[9][25] == '4',
      "'AFR' is type 0 (no unit conversion); the shipped 'Lambda1' row (type 4) is unchanged")
# the photo: 265.96 = 181 x 0.09996 x 14.7 = 181 x 0.0068 x 14.7 x 14.7 (the display converted twice)
check(round(181 * 0.09996 * 14.7, 2) == 265.96 and round(181 * 0.0068 * 14.7, 1) == 18.1,
      'photo arithmetic: 181 x 0.09996 x 14.7 = 265.96; 181 x 0.0068 x 14.7 = 18.1')
# Speed: group 42 byte 0 = VSS1 in 0.1 m/s (CAN document: ms-1, x10); the INI's msToPrefUnitsScale is 0.22369 per count in mph (0.36 in km/h)
check(near(decode(R['Speed'], put([0] * 8, 0, 2, 100)), 22.369) and near(decode(R['Speed'], put([0] * 8, 0, 2, 268)), 59.95, 0.01) and R['Speed'][25] == '0',
      'Speed: raw 100 (10 m/s) -> 22.4 mph, raw 268 -> 59.9 mph, sensor type 0 (the gauge does not convert it again)')
_ini_t = open(ini_p, encoding='latin-1').read()
check('{ prefSpeedUnits == 0 ?  0.22369 :  0.36 }' in _ini_t and 'vss1             = scalar, U16,  336' in _ini_t, 'INI: VSS1 is U16 at 336 with msToPrefUnitsScale 0.22369 (mph) / 0.36 (km/h)')
# VVT
for deg, raw in ((39.0, 390), (-3.4, -34), (24.6, 246), (0.0, 0)):
    check(near(decode(R['VVT Angle'], put([0] * 8, 0, 2, raw)), deg), 'VVT Angle: raw %d -> %.1f deg' % (raw, deg))
check(near(decode(R['VVT Target'], put([0] * 8, 0, 2, 246)), 24.6), 'VVT Target: raw 246 -> 24.6 deg')
check(near(decode(R['VVT Duty'], put([0] * 8, 0, 1, 94)), 94 * 0.392), 'VVT Duty: raw 94 -> 36.85 %')
# knock
check(near(decode(R['Knock In'], put([0] * 8, 0, 2, 362)), 36.2), 'Knock In: raw 362 -> 36.2 %')
f = [65, 98, 91, 60, 0, 0, 0, 0]
check([round(decode(R['Knock Cyl %d' % i], f), 1) for i in (1, 2, 3, 4)] == [26.0, 39.2, 36.4, 24.0],
      'Knock Cyl 1-4: raw 65/98/91/60 -> 26.0/39.2/36.4/24.0 % (the 99th-percentile levels of the 12-13..12-19 logs)')
# launch and cut bits
f = [0, 0b00001100, 0b00000001, 0, 0, 0, 0, 0]
check([decode(R[n], f) for n in ('Launch Armed', 'Launch Active', 'Fuel Cut')] == [1, 1, 1], 'status2 = 0b1100, status3 = 1 -> armed 1, active 1, fuel cut 1')
f = [0, 0b00000100, 0b10000000, 0, 0, 0, 0, 0]
check([decode(R[n], f) for n in ('Launch Armed', 'Launch Active', 'Fuel Cut')] == [1, 0, 0], 'status2 = 0b0100, status3 = 0b10000000 -> armed 1, active 0, fuel cut 0')
f = [0, 0b11110011, 0b11111110, 0, 0, 0, 0, 0]
check([decode(R[n], f) for n in ('Launch Armed', 'Launch Active', 'Fuel Cut')] == [0, 0, 0], 'other bits set -> all three read 0 (no cross-talk)')

# ---- byte positions: transcription of the MegaSquirt CAN broadcast document 2.1 -----------------------
# name: (group, byte in group, size, signed, scale)  [doc: multiply / divide]
DOC = {
    'AFR': (31, 0, 1, False, 0.1),            # AFR1 group 31 offset 0, /10
    'AFR Target': (1, 4, 1, False, 0.1),      # afrtgt1 group 1 offset 4, /10
    'VVT Angle': (44, 0, 2, True, 0.1),       # vvt_ang1, /10
    'VVT Target': (45, 0, 2, True, 0.1),      # vvt_target1, /10
    'VVT Duty': (46, 0, 1, False, 0.392),     # vvt_duty1, 392 / 1000
    'Knock In': (4, 0, 2, True, 0.1),         # knock, /10
    'Knock Cyl 1': (48, 0, 1, False, 0.4),    # knock_cyl1..4, 4 / 10
    'Knock Cyl 2': (48, 1, 1, False, 0.4),
    'Knock Cyl 3': (48, 2, 1, False, 0.4),
    'Knock Cyl 4': (48, 3, 1, False, 0.4),
    'Launch Armed': (10, 1, 1, False, 1),     # status2 byte (bit 2)
    'Launch Active': (10, 1, 1, False, 1),    # status2 byte (bit 3)
    'Fuel Cut': (10, 2, 1, False, 1),         # status3 byte (bit 0)
}
for n, (g, b, sz, sg, sc) in DOC.items():
    c = R[n]
    ok = (int(c[1], 16) == 1520 + g and int(c[3]) == b and int(c[4]) == sz and (c[5] == '0') == sg and near(float(c[10]), sc))
    check(ok, "'%s' = id 1520+%d (0x%X), byte %d, %d byte(s), %s, x%s" % (n, g, 1520 + g, b, sz, 'signed' if sg else 'unsigned', sc))

# ---- scales and bit masks against the MS3 1.6.1 INI ---------------------------------------------------
ini = open(ini_p, encoding='latin-1').read()
oc = ini.split('[OutputChannels]')[1].split('\n[')[0]


def ini_scalar(name):
    return [(m.group(1), float(m.group(2))) for m in re.finditer(r'^\s*%s\s*=\s*scalar,\s*([SU]\d\d),\s*\d+\s*,\s*"[^"]*"\s*,\s*([\d.]+)' % name, oc, re.M)]


for ininame, tri in (('afr1', 'AFR'), ('afrtgt1', 'AFR Target'), ('knock', 'Knock In'), ('vvt_ang1', 'VVT Angle'),
                     ('vvt_target1', 'VVT Target'), ('vvt_duty1', 'VVT Duty'), ('knock_cyl01', 'Knock Cyl 1'),
                     ('knock_cyl04', 'Knock Cyl 4')):
    defs = ini_scalar(ininame)
    c = R[tri]
    want = ('S' if c[5] == '0' else 'U') + '%02d' % (8 * int(c[4]))
    check(any(t == want and near(s, float(c[10])) for t, s in defs),
          "INI %s: type %s scale %s matches '%s'" % (ininame, want, c[10], tri))
for tri, expr in (('Launch Armed', 'status2 & 4'), ('Launch Active', 'status2 & 8'), ('Fuel Cut', 'status3 & 1')):
    check(re.search(r'=\s*\{\s*%s\s*\}' % re.escape(expr), ini) is not None and int(R[tri][7]) == int(expr.split('&')[1]),
          "INI indicator {%s} matches the mask of '%s'" % (expr, tri))
check('"status: Launch Armed"' in ini and '"status: Launch Active"' in ini and '"status: Fuel Cut"' in ini,
      'INI labels: status: Launch Armed / Launch Active / Fuel Cut')

# ---- every CAN group these rows read is switched on in tune 19b -----------------------------------------
t = open(tune_p, encoding='latin-1').read()
C = {}
for m in re.finditer(r'<constant([^>]*)>(.*?)</constant>', t, re.S):
    a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    C[a['name']] = m.group(2).strip()
check(C.get('can_outpc_gp00_master') == '"On"' and float(C.get('can_outpc_msg', '0')) == 1520.0,
      'tune 19b: broadcast master On, base identifier 1520 (the ids in the new rows are 1520 + group)')
_UNUSED = (13, 14, 15, 17, 22, 23, 33)   # tune 19d: generic sensors, boost control, EGT, gear: nothing on this car feeds them (their TRI rows stay, they read zeros)
for g in sorted({int(R[n][1], 16) - 1520 for n in DOC}):
    rate = C.get('can_outpc_gp%02d' % g)
    if g in _UNUSED:
        check(rate == '"Off"', 'tune 19d: group %d (id 0x%X) has no data on this car and is off' % (g, 1520 + g))
    else:
        check(rate not in (None, '"Off"'), 'tune 19d: group %d (id 0x%X) is on at %s' % (g, 1520 + g, rate))

# ---- real logs ---------------------------------------------------------------------------------------------
logs = sorted(glob.glob(log_glob))
check(len(logs) >= 3, 'found %d logs 12-16..12-19' % len(logs))
armed = active = fcut = lt = lt_armed = 0
mx = {'Knock in': 0.0, 'VVT duty 1': 0.0}
for lp in logs:
    L = mlglib.load(lp)
    s2, s3, ltm = mlglib.col(L, 'Status2'), mlglib.col(L, 'Status3'), mlglib.col(L, 'SPK: Launch Timing')
    for a, b, c in zip(s2, s3, ltm):
        a, b = int(a), int(b)
        armed += bool(a & 4)
        active += bool(a & 8)
        fcut += bool(b & 1)
        if c > 0.5:
            lt += 1
            lt_armed += bool(a & 4)
    for k in mx:
        mx[k] = max(mx[k], max(mlglib.col(L, k)))
check(armed > 0 and active > 0 and fcut > 0, 'logs: status2 bit 2 (armed) %d, bit 3 (active) %d, status3 bit 0 (fuel cut) %d samples' % (armed, active, fcut))
check(lt > 0 and lt == lt_armed, 'logs: all %d samples where the launch limiter acts (SPK: Launch Timing > 0) have the armed bit set' % lt)
check(mx['Knock in'] < 100 and mx['VVT duty 1'] <= 100, 'logs: knock level (max %.1f) and VVT duty (max %.1f) sit inside the 0-100 scale' % (mx['Knock in'], mx['VVT duty 1']))

print('\n%d PASS, %d FAIL' % (PASS, FAIL))
print('ALL CHECKS PASSED' if FAIL == 0 else 'SOME CHECKS FAILED')
sys.exit(1 if FAIL else 0)
