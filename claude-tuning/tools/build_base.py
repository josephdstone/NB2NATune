"""Restart from AMP's base tune (11-29, the owner: "Start over from base tune").
Applies only engine-specific calibrations to tunes/AMP_base_MSPNPPro_MM0105_1.6.1.msq; everything else is AMP's.
Usage: py -3 tools\\build_base.py tunes\\AMP_base_MSPNPPro_MM0105_1.6.1.msq tunes\\Restart_AMPbase_2026-11-29.msq
Byte-preserving outside the edited values (ISO-8859-1, line endings kept)."""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, 'rb').read().decode('latin-1')
def set_scalar(name, value):
    global t
    rx = re.compile(r'(<constant[^>]*\bname="%s"[^>]*>)([^<]*)(</constant>)' % re.escape(name))
    m = rx.search(t); assert m, name
    t = t[:m.start(2)] + value + t[m.end(2):]

# B1. Ignition reference: 10 deg, checked with a timing light against fixed 10 deg after the balancer was replaced.
#     AMP's 0 would put every spark event 10 deg off on this engine.
set_scalar('triggerOffset', '10.0')
# B2. Cranking advance 10 deg BTDC (the INI: "Typically 5-10 deg BTDC"); set together with B1 on this car.
set_scalar('crank_timing', '10.0')
# B3. Cam sensor absolute angle range measured on this engine (VVT angle reads 264.6 deg at rest in every 11-29 log).
set_scalar('vvt_min_ang1', '264.6')
set_scalar('vvt_max_ang1', '310.1')

# File hygiene: AMP's file stores the degree sign as UTF-8 (C2 B0) inside ISO-8859-1, which makes TunerStudio warn
# "MSQ Units Mismatch ... Â°F". Store it as the single byte B0.
t = t.replace('Â°', '°')
open(dst, 'wb').write(t.encode('latin-1'))
print("written", dst)
