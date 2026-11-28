import struct,sys
d=open('Payload/SWCampus.app/SWCampus','rb').read()
ncmds=struct.unpack_from('<I',d,16)[0]; off=32; secs=[]
for _ in range(ncmds):
    cmd,cs=struct.unpack_from('<II',d,off)
    if cmd==0x19:
        n=struct.unpack_from('<I',d,off+64)[0]; so=off+72
        for _i in range(n):
            nm=d[so:so+16].rstrip(bytes([0])).decode()
            a,s,o=struct.unpack_from('<QQI',d,so+32)
            secs.append((nm,a,s,o))
            so+=80
    off+=cs
def region(va,back=0x100,fwd=0x400):
    for nm,a,s,o in secs:
        if a<=va<a+s:
            lo=max(0,va-a-back); hi=min(s,va-a+fwd)
            return nm,a,d[o+lo:o+hi],(a+lo)
    return None,None,None,None
for va in [0x104e730458,0x104e730478,0x104e7303b8,0x104e7303d8,0x104e7303f8,0x104e730418,0x104e733000]:
    nm,a,chunk,base_va=region(va)
    print('== %#x section=%s'%(va,nm))
    if chunk is None: continue
    cur=b''; cs=0
    for i,b in enumerate(chunk):
        if 32<=b<127:
            if not cur: cs=i
            cur+=bytes([b])
        else:
            if len(cur)>=5: print('   %#x %s'%(base_va+cs,cur.decode()))
            cur=b''
    if len(cur)>=5: print('   %#x %s'%(base_va+cs,cur.decode()))

