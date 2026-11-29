import struct, sys, csv
p=sys.argv[1]; out=sys.argv[2]
d=open(p,'rb').read()
ver,ts,infoStart,dataBegin,reclen,nf=struct.unpack('>HIIIHH',d[6:24])
print(ver,ts,infoStart,dataBegin,reclen,nf)
types={16:('B',1),0:('B',1),1:('b',1),2:('>H',2),3:('>h',2),4:('>I',4),5:('>i',4),6:('>q',8),7:('>f',4),
       10:('B',1),11:('>H',2),12:('>I',4)}
fields=[]
o=24
for i in range(nf):
    t=d[o]; name=d[o+1:o+35].split(b'\0')[0].decode('latin1'); units=d[o+35:o+45].split(b'\0')[0].decode('latin1')
    style=d[o+45]; scale,trans=struct.unpack('>ff',d[o+46:o+54]); digits=d[o+54]
    cat=d[o+55:o+89].split(b'\0')[0].decode('latin1')
    fields.append((t,name,units,scale,trans))
    o+=89
rows=[];markers=[]
o=dataBegin
size=reclen
while o+4+size<=len(d):
    typ=d[o]; ctr=d[o+1]
    if typ==0:
        b=d[o+4:o+4+reclen]; blockts=struct.unpack('>H',d[o+2:o+4])[0]
        # timestamp is first field? in v2 first field Time is U16 ... handled as field
        vals=[];q=0
        for t,name,u,sc,tr in fields:
            f,n=types[t]
            if t in (10,11,12):
                v=struct.unpack(f,b[q:q+n])[0]
            else:
                v=struct.unpack(f,b[q:q+n])[0]*sc+tr*sc if False else (struct.unpack(f,b[q:q+n])[0]+tr)*sc
            vals.append(v);q+=n
        vals.append(blockts); rows.append(vals)
        o+=4+reclen+1
    else:
        # marker: type1, counter, ts u16, 50 bytes message, crc
        markers.append((len(rows),d[o+4:o+54].split(b'\0')[0].decode('latin1')))
        o+=4+50
print(len(rows),'rows',len(markers),'markers', markers[:10])
w=csv.writer(open(out,'w'))
w.writerow([f"{n}" for _,n,_,_,_ in fields]+["blockts"])
w.writerows(rows)
print([ (n,u) for _,n,u,_,_ in fields][:12])
