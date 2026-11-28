import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
ncmds=struct.unpack_from('<I',d,16)[0]; off=32; secs={}
for _ in range(ncmds):
    cmd,cs=struct.unpack_from('<II',d,off)
    if cmd==0x19:
        n=struct.unpack_from('<I',d,off+64)[0]; so=off+72
        for _i in range(n):
            nm=d[so:so+16].rstrip(bytes([0])).decode()
            a,s,o=struct.unpack_from('<QQI',d,so+32)
            if nm not in secs: secs[nm]=(a,s,o)
            so+=80
    off+=cs
a,s,o=secs['__const']
want={60.0,1439.0,1440.0,23.0,1.0/60,0.5,30.0,65.0,5.0,3.0,2.0,0.0}
hits={}
for i in range(0,s-8,8):
    v=struct.unpack_from('<d',d,o+i)[0]
    if v in want or (abs(v-1439.0)<1e-9) or (abs(v-23.9833)<0.01):
        hits.setdefault(v,[]).append(a+i)
for k in sorted(hits): print(k, [hex(x) for x in hits[k][:6]])
