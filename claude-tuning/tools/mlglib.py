"""Minimal MLVLG v2 loader (same logic as parse.py) returning columns by name."""
import struct
TYPES = {16:('B',1),0:('B',1),1:('b',1),2:('>H',2),3:('>h',2),4:('>I',4),5:('>i',4),6:('>q',8),7:('>f',4),10:('B',1),11:('>H',2),12:('>I',4)}
def load(path):
    d = open(path,'rb').read()
    if d[:5] != b'MLVLG': raise ValueError("not MLVLG")
    ver,ts,info,dbeg,rl,nf = struct.unpack('>HIIIHH', d[6:24])
    fields=[]; o=24
    for i in range(nf):
        t=d[o]; name=d[o+1:o+35].split(b'\0')[0].decode('utf-8','replace'); units=d[o+35:o+45].split(b'\0')[0].decode('utf-8','replace')
        sc,tr=struct.unpack('>ff',d[o+46:o+54]); fields.append((t,name,units,sc,tr)); o+=89
    rows=[]; marks=[]; o=dbeg
    while o+4+rl<=len(d):
        if d[o]==0:
            b=d[o+4:o+4+rl]; q=0; vals=[]
            for t,name,u,sc,tr in fields:
                f,n=TYPES[t]; raw=struct.unpack(f,b[q:q+n])[0]
                vals.append(raw if t in (10,11,12) else (raw+tr)*sc); q+=n
            rows.append(vals); o+=4+rl+1
        else:
            marks.append((len(rows), d[o+4:o+54].split(b'\0')[0].decode('latin1'))); o+=54
    names=[f[1] for f in fields]
    return dict(names=names, units=[f[2] for f in fields], rows=rows, marks=marks, ts=ts)
def col(L, name):
    i = L['names'].index(name); return [r[i] for r in L['rows']]
