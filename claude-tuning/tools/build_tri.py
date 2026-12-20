"""Build the owner's CANchecked gauge file S-MS3-NB2.TRI from CANchecked's S-MS3.TRI.

Usage: python3 -I tools/build_tri.py gauge/base/S-MS3.TRI gauge/S-MS3-NB2.TRI

The owner's gauge is the CANchecked MFA 2.0 Gen2 (NB). CANchecked gives it the MFD15 Gen2
manual, so the base is the MFD15 MegaSquirt-3 file `S-MS3.TRI` (56 sensor rows, 26 data
columns, a trailing ';', LF line ends, ASCII).

The first 56 rows are copied byte for byte: the gauge's pages point at sensors by their
position in the file, so nothing may be deleted, moved or changed (MFD15 Gen2 manual 8.2).
New sensors are appended after them.

Row layout (MFD15 Gen2 manual, Table 1; columns 1-26):
 1 header(0) 2 CAN id (hex) 3 format (0 = big endian) 4 start byte 5 length in bytes
 6 unsigned (1) / signed (0) 7 shift 8 mask 9 decimals 10 name (15 chars max)
 11 initCalc (value = ((raw & mask) >> shift) * initCalc + initOffset) 12 initOffset
 13-18 zeros 19 min 20 max 21 RefSensor (255 = none) 22-25 zeros (RefValue, pop, blink)
 26 sensor type (0 none, 1 pressure, 2 temperature, 3 speed, 4 combustion ratio).
 Every existing CAN row of S-MS3.TRI has the same shape, which these rows copy.

The CAN id is 1520 (0x5F0, the base set in tune 19b) + the group number. Byte positions are
the MegaSquirt "CAN realtime data broadcast protocol" document (2016-02-17), section 2.1,
the same document CANchecked's own S-MS3 rows follow (its offsets differ from the INI's
output-channel offsets for many fields, and the AFR byte it gives, group 31 byte 0, is the one
the owner's gauge read correctly). Scales are checked against the MS3 1.6.1 INI by
tools/test_tri.py.

Why 'AFR' and 'AFR Target' are added with sensor type 0: the owner's gauge showed 265.96
while TunerStudio showed 18.1 (265.96 = 18.09 x 14.7). With type 0 ("none") the display
does no unit conversion, so the value shown is exactly raw x 0.1, the same number
TunerStudio shows, whatever the gauge's lambda/AFR unit setting is. The shipped 'Lambda1'
row (type 4) stays where it is.
"""
import sys

# name, CAN id, start byte, length, unsigned, shift, mask, decimals, initCalc, initOffset, min, max, type
NEW = [
    # AFR as TunerStudio shows it (group 31 byte 0 = AFR x 10; group 1 byte 4 = AFR target x 10)
    ('AFR',           '60F', 0, 1, 1, 0, 0, 1, '0.1',   '0', '10', '20', 0),
    ('AFR Target',    '5F1', 4, 1, 1, 0, 0, 1, '0.1',   '0', '10', '20', 0),
    # VVT (groups 44, 45, 46: angle, target, duty of cam 1)
    ('VVT Angle',     '61C', 0, 2, 0, 0, 0, 1, '0.1',   '0', '-5', '50', 0),
    ('VVT Target',    '61D', 0, 2, 0, 0, 0, 1, '0.1',   '0', '-5', '50', 0),
    ('VVT Duty',      '61E', 0, 1, 1, 0, 0, 1, '0.392', '0', '0',  '100', 0),
    # Knock (group 4 byte 0 = knock input %; group 48 bytes 0-3 = knock % cylinders 1-4)
    ('Knock In',      '5F4', 0, 2, 0, 0, 0, 1, '0.1',   '0', '0',  '100', 0),
    ('Knock Cyl 1',   '620', 0, 1, 1, 0, 0, 1, '0.4',   '0', '0',  '100', 0),
    ('Knock Cyl 2',   '620', 1, 1, 1, 0, 0, 1, '0.4',   '0', '0',  '100', 0),
    ('Knock Cyl 3',   '620', 2, 1, 1, 0, 0, 1, '0.4',   '0', '0',  '100', 0),
    ('Knock Cyl 4',   '620', 3, 1, 1, 0, 0, 1, '0.4',   '0', '0',  '100', 0),
    # Launch and cut flags (group 10: status2 = byte 1, status3 = byte 2). Bits as the INI
    # [Indicators] define them: launchYesNo = status2 & 4 "Launch Armed", launchActive =
    # status2 & 8 "Launch Active", fuelCutActive = status3 & 1 "Fuel Cut". Masks are decimal
    # (S-SYV.TRI writes shift 3 / mask 8); 1, 4 and 8 are the same in hex.
    ('Launch Armed',  '5FA', 1, 1, 1, 2, 4, 0, '1',     '0', '0',  '1',   0),
    ('Launch Active', '5FA', 1, 1, 1, 3, 8, 0, '1',     '0', '0',  '1',   0),
    ('Fuel Cut',      '5FA', 2, 1, 1, 0, 1, 0, '1',     '0', '0',  '1',   0),
]


def row(r):
    name, cid, byte, ln, uns, shift, mask, dec, mult, off, mn, mx, typ = r
    assert len(name) <= 15 and all(c.isalnum() or c == ' ' for c in name), name
    return ';'.join(['0', cid, '0', str(byte), str(ln), str(uns), str(shift), str(mask), str(dec),
                     name, mult, off, '0', '0', '0', '0', '0', '0', mn, mx, '255', '0', '0', '0', '0',
                     str(typ)]) + ';\n'


def main(src, dst):
    base = open(src, 'rb').read()
    assert base.endswith(b'\n') and b'\r' not in base
    # Speed (group 42 byte 0 = VSS1, the CAN document's unit is 0.1 m/s: INI `msToPrefUnitsScale` is 0.22369 per raw count in mph, 0.36 in km/h). The shipped row has
    # initCalc 0.1 (m/s) and sensor type 3 (speed): the gauge then showed a speed far too low (the owner 12-20) and its gear calculation read neutral. Fixed in place so the
    # pages keep pointing at it: initCalc 0.22369 (mph) and sensor type 0, which the gauge does not convert (the AFR row showed that type 0 is left alone).
    old_speed = b'0;61A;0;0;2;1;0;0;1;Speed;0.1;0;0;0;0;0;0;0;-1;250;255;0;0;0;0;3;\n'
    new_speed = b'0;61A;0;0;2;1;0;0;1;Speed;0.22369;0;0;0;0;0;0;0;-1;250;255;0;0;0;0;0;\n'
    assert base.count(old_speed) == 1
    base = base.replace(old_speed, new_speed)
    out = base + ''.join(row(r) for r in NEW).encode('ascii')
    open(dst, 'wb').write(out)
    print('wrote', dst, len(out), 'bytes,', out.count(b'\n'), 'rows')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
