import struct, sys
d=open('Payload/SWCampus.app/SWCampus','rb').read()
ncmds=struct.unpack_from('<I',d,16)[0]; off=32; secs={}
for _ in range(ncmds):
    cmd,cs=struct.unpack_from('<II',d,off)
    if cmd==0x19:
        n=struct.unpack_from('<I',d,off+64)[0]; so=off+72
        for _i in range(n):
            nm=d[so:so+16].rstrip(bytes([0])).decode(); a,s,o=struct.unpack_from('<QQI',d,so+32)
            if nm not in secs: secs[nm]=(a,s,o)
            so+=80
    off+=cs
def rd(va,n):
    for nm,(a,s,o) in secs.items():
        if a<=va<a+s: return d[o+(va-a):o+(va-a)+n]
    return None
def cf(va):
    b=rd(va,32)
    if not b or len(b)<32: return '<unmapped %x>'%va
    isa,flags,p,ln=struct.unpack_from('<QQQQ',b,0)
    raw=rd(p, ln*2 if (flags & 0x10) else max(ln,1)) or b''
    return raw.decode('utf-16-le' if (flags & 0x10) else 'utf-8','replace')
for a in [int(x,16) for x in sys.argv[1:]]:
    print(hex(a), repr(cf(a)))
