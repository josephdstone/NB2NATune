"""Vet a VE Analyze / autotune export before any of it goes into a tune.
Usage: python3 tools/autotune_diff.py BASE.msq EXPORT.msq LOG.mlg [LOG.mlg ...]
Prints the % change grid (EXPORT vs BASE) and a verdict per changed cell:
  ACCEPT      30-70 kPa row, the log's steady-state factor (tools/veweighted.py on BASE) has n >= 100 and agrees
              with the autotune's change within 4 points, same direction
  REJECT-ROW  15/25 kPa rows (closed-throttle coast, wideband unreliable) or 80 kPa and up (full throttle here: pull
              evidence only, never autotune)
  REJECT-DISAGREE  the log's factor contradicts the autotune (different direction or more than 4 points apart)
  NO-EVIDENCE      no steady-state data in these logs for that cell: leave at BASE
IMPORTANT: the logs must have been recorded with BASE loaded in the ECU (not with the autotune's live table), otherwise
the factors measure the wrong table. Use as many warm, steady logs as you have; few logs give mostly NO-EVIDENCE.
Exit code 0 always; the point is the printout. Only the ACCEPT list is a candidate for a numbered step."""
import sys, re, subprocess, os
here = os.path.dirname(os.path.abspath(__file__))
R = [15, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 125, 150, 175, 200]
C = [700, 900, 1200, 1400, 2000, 2600, 3100, 3700, 4300, 4900, 5400, 6000, 6500, 7000, 7200, 7500]

def grid(tune):
    out = subprocess.check_output([sys.executable, '-I', os.path.join(here, 'dump.py'), tune, 'veTable1']).decode().split()
    v = [float(x) for x in out if re.fullmatch(r'-?\d+(\.\d+)?', x)][-256:]
    assert len(v) == 256, len(v)
    return v

def factors(base, logs):
    out = subprocess.check_output([sys.executable, '-I', os.path.join(here, 'veweighted.py'), base] + logs, stderr=subprocess.STDOUT).decode()
    f = {}
    for ln in out.splitlines():
        m = re.match(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+)\s+[\d.]+\s+[\d.]+\s*->', ln)
        if m: f[(int(m.group(1)), int(m.group(2)))] = (int(m.group(3)), float(m.group(4)))
    return f

def verdict(r, c, pct, fac):
    if r <= 25 or r >= 80: return 'REJECT-ROW'
    n_f = fac.get((r, c))
    if not n_f or n_f[0] < 100: return 'NO-EVIDENCE'
    need = (n_f[1] - 1) * 100
    if pct * need <= 0 and abs(pct) > 1: return 'REJECT-DISAGREE'
    return 'ACCEPT' if abs(pct - need) <= 4 else 'REJECT-DISAGREE'

if __name__ == '__main__':
    base, exp, logs = sys.argv[1], sys.argv[2], sys.argv[3:]
    a, b = grid(base), grid(exp)
    fac = factors(base, logs)
    print('rpm:  ' + ' '.join('%5d' % c for c in C))
    for i, r in enumerate(R):
        print('%3d  ' % r + ' '.join(('%+5.1f' % ((b[i*16+j]/a[i*16+j]-1)*100) if abs(b[i*16+j]-a[i*16+j]) > 1e-9 else '    .') for j in range(16)))
    tot = {}; acc = []
    for i, r in enumerate(R):
        for j, c in enumerate(C):
            if abs(b[i*16+j]-a[i*16+j]) < 1e-9: continue
            pct = (b[i*16+j]/a[i*16+j]-1)*100
            v = verdict(r, c, pct, fac); tot[v] = tot.get(v, 0) + 1
            if v == 'ACCEPT': acc.append((r, c, a[i*16+j], b[i*16+j]))
    print('\nverdicts:', ', '.join('%s %d' % kv for kv in sorted(tot.items())) or 'no cells differ')
    for r, c, o, n in acc: print('  ACCEPT %3d kPa x %4d rpm  %.1f -> %.1f' % (r, c, o, n))
