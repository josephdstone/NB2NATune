"""Independent Python parse of the MLVLG v2 fixture. Prints the values asserted in MlgTests.cs.
Run:  python3 -I tools/golden_mlg.py
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "tests", "Ms3Studio.Core.Tests", "TestData")
import struct
p = os.path.join(DATA, "log_2026-11-24_20.13.04.mlg")
d = open(p,'rb').read()
ver,ts,infoStart,dataBegin,reclen,nf = struct.unpack('>HIIIHH', d[6:24])
print("hdr", ver, ts, infoStart, dataBegin, reclen, nf, "len", len(d))
types={16:('B',1),0:('B',1),1:('b',1),2:('>H',2),3:('>h',2),4:('>I',4),5:('>i',4),6:('>q',8),7:('>f',4),10:('B',1),11:('>H',2),12:('>I',4)}
fields=[]; o=24
for i in range(nf):
    t=d[o]; name=d[o+1:o+35].split(b'\0')[0].decode('latin1'); units=d[o+35:o+45].split(b'\0')[0].decode('latin1')
    scale,trans=struct.unpack('>ff',d[o+46:o+54]); digits=d[o+54]
    fields.append((t,name,units,scale,trans,digits)); o+=89
rows=[]; bts=[]; o=dataBegin; nmark=0
while o+4+reclen<=len(d):
    if d[o]==0:
        b=d[o+4:o+4+reclen]; vals=[]; q=0
        for t,name,u,sc,tr,dg in fields:
            f,n=types[t]; raw=struct.unpack(f,b[q:q+n])[0]
            vals.append(raw if t in (10,11,12) else (raw+tr)*sc); q+=n
        rows.append(vals); bts.append(struct.unpack('>H',d[o+2:o+4])[0]); o+=4+reclen+1
    else:
        nmark+=1; o+=54
print("rows", len(rows), "markers", nmark, "recsum", sum(types[f[0]][1] for f in fields))
names=[f[1] for f in fields]
print("empty names", sum(1 for n in names if n==""))
want=["Time","RPM","MAP","AFR","CLT","Batt V","SPK: Spark Advance"]
for w in want:
    print(w, "idx", names.index(w) if w in names else None, [ (f[0],f[2],f[3],f[4]) for f in fields if f[1]==w])
idx=[names.index(w) for w in want]
for r in [0,50,100,800,1638]:
    print(r, {w: repr(rows[r][i]) for w,i in zip(want,idx)})
print("blockts first/last", bts[0], bts[-1], "len", len(bts))
# aggregate checks
import statistics
rpm=[r[names.index("RPM")] for r in rows]
print("max rpm", max(rpm), "min", min(rpm))
print("time last", rows[-1][0], "monotonic raw?", all(rows[i][0]<=rows[i+1][0] for i in range(len(rows)-1)))
