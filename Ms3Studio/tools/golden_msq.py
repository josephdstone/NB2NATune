"""Independent Python read of the .msq fixtures. Prints the values asserted in MsqTests.cs.
Run:  python3 -I tools/golden_msq.py
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "tests", "Ms3Studio.Core.Tests", "TestData")
import re, sys
p = os.path.join(DATA, "CurrentTune.msq")
raw = open(p, "rb").read()
text = raw.decode("utf-8")  # strict, like the C# loader
rx = re.compile(r'<(?P<tag>constant|pcVariable)(?P<attrs>(?:\s+[\w:\-]+="[^"]*")*)\s*>(?P<body>.*?)</(?P=tag)>', re.S)
arx = re.compile(r'([\w:\-]+)="([^"]*)"')
ents = {}
order = []
n = 0
for m in rx.finditer(text):
    attrs = dict(arx.findall(m.group("attrs")))
    if "name" not in attrs: continue
    n += 1
    ents[attrs["name"]] = (attrs, m.group("body"))
    order.append(attrs["name"])
print("count", n, "unique", len(ents))
for k in ["triggerOffset","crank_timing","crankingRPM","timing_flags","veTable1","wueBins"]:
    a,b = ents[k]
    print(k, a, repr(b[:80]))
def arr(name):
    a,b = ents[name]
    toks = b.split()
    r = int(a.get("rows",1)); c = int(a.get("cols",1))
    assert len(toks)==r*c,(name,len(toks),r,c)
    return [[float(toks[i*c+j]) for j in range(c)] for i in range(r)], toks
ve,toks = arr("veTable1")
print("ve[0][0]", ve[0][0], "ve[5][1]", ve[5][1], "ve[6][2]", ve[6][2], "ve[15][15]", ve[15][15])
print("ve tokens sample", toks[:6])
w,wt = arr("wueBins")
print("wue", [r[0] for r in w], wt)
print("deg signs utf8 pairs", raw.count(b"\xc2\xb0"), "len", len(raw))
print("latin1 len", len(text.encode("latin-1")), "b0 count", text.encode("latin-1").count(b"\xb0"))
a = open(os.path.join(DATA, "CurrentTune_crank10.msq"),"rb").read()
print("crank10 len", len(a), "valid utf8?", end=" ")
try: a.decode("utf-8"); print("yes")
except: print("no (latin-1)")
t2 = text.replace
mod = text
a_attrs,a_body = ents["crank_timing"]
i = text.index(a_body, text.index('name="crank_timing"'))
mod = text[:i] + a_body.replace("0.0","10.0") + text[i+len(a_body):]
print("expected equal:", mod.encode("latin-1") == a)
