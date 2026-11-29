import re, sys
p = sys.argv[1]
s = open(p, encoding='latin1').read()
C = {}
for m in re.finditer(r'<constant([^>]*)>(.*?)</constant>', s, re.S):
    a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    C[a['name']] = (a, m.group(2).split())
def v(n): return " ".join(C[n][1]) if n in C else "-"
def grid(name, xn, yn, fmt="%5s"):
    a, t = C[name]; r, c = int(a['rows']), int(a['cols'])
    x = C[xn][1]; y = C[yn][1]
    print("\n%s (%s) rows=%s(%s) cols=%s(%s)" % (name, a.get('units',''), yn, r, xn, c))
    print("        " + "".join(fmt % xx.split('.')[0] for xx in x))
    for i in reversed(range(r)):
        print("%7s " % y[i] + "".join(fmt % t[i*c+j] for j in range(c)))
for n in sys.argv[2:]:
    if n.startswith('@'):
        args = n[1:].split(',')
        grid(*args)
    else:
        a = C.get(n)
        print("%-28s %-8s %s" % (n, a[0].get('units','') if a else '', v(n)))
