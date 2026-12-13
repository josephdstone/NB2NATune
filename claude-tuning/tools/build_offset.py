"""build_offset.py SRC.msq DST.msq VALUE -- copy SRC with triggerOffset set to VALUE degrees; nothing else changes (byte-identical elsewhere)."""
import re, sys
src, dst, val = sys.argv[1], sys.argv[2], float(sys.argv[3])
t = open(src, 'rb').read().decode('latin-1')
rx = re.compile(r'(<constant[^>]*\bname="triggerOffset"[^>]*>)([^<]*)(</constant>)'); m = rx.search(t); assert m
t = t[:m.start(2)] + '%.1f' % val + t[m.end(2):]
open(dst, 'wb').write(t.encode('latin-1')); print('triggerOffset %s -> %.1f, wrote %s' % (m.group(2), val, dst))
