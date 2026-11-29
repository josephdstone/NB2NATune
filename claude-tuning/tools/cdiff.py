import re, sys
def consts(p):
    s = open(p, encoding='latin1').read()
    out = {}
    for m in re.finditer(r'<constant([^>]*)>(.*?)</constant>', s, re.S):
        nm = re.search(r'name="([^"]+)"', m.group(1)).group(1)
        out[nm] = m.group(2).split()
    sig = re.search(r'signature="([^"]*)"', s)
    return out, sig.group(1) if sig else None
(a, sa), (b, sb) = consts(sys.argv[1]), consts(sys.argv[2])
print("sig A", sa, "| sig B", sb)
skip = ('qfrt', 'UNALLOC', 'portusage', 'logField')
for k in b:
    if k.startswith(skip): continue
    if k not in a: print("NEW in B:", k); continue
    if a[k] != b[k]:
        if len(b[k]) == 1: print("%-28s %s -> %s" % (k, a[k][0], b[k][0]))
        else:
            n = sum(1 for x, y in zip(a[k], b[k]) if x != y)
            print("%-28s table: %d of %d cells differ" % (k, n, len(b[k])))
