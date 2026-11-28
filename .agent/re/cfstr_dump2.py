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
def rd(va,n):
    for nm,(a,s,o) in secs.items():
        if a<=va<a+s: return d[o+(va-a):o+(va-a)+n]
    return None
def dec(va):
    b=rd(va,32)
    if not b or len(b)<32: return None
    isa,flags,ptr,ln=struct.unpack('<QQQQ',b,0)
    if flags & 0x10:
        raw=rd(ptr,ln*2); enc='utf-16-le'
    else:
        raw=rd(ptr,ln); enc='utf-8'
    if raw is None: return ('<out of range %#x>'%ptr)
    return raw.decode(enc,'replace')
import sys
for va in [0x104e737b8,0x104e737d8,0x104e737f8,0x104e73818,0x104e73838,0x104e73858,0x104e73878,0x104e73898]:
    print(hex(va), dec(va))
