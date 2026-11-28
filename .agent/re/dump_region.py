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
cs=[v for k,v in secs.items() if k=='__cstring'][0]
a0,s0,o0=cs
print('cstring range %#x-%#x'%(a0,a0+s0))
seg=d[o0:o0+s0]
start=0x104e730000
lo=start-a0; hi=lo+0x900
chunk=seg[lo:hi]
cur=b''; curstart=lo
for i,b in enumerate(chunk):
    if 32<=b<127:
        if not cur: curstart=lo+i
        cur+=bytes([b])
    else:
        if len(cur)>=6: print('%#x %s'%(a0+curstart, cur.decode()))
        cur=b''

