import struct, sys
VA=0x100000000; PA=0
SEGS=[(0x100000000,0x0,0x4cac000),(0x104cac000,0x4cac000,0x320000),(0x104fcc000,0x4fcc000,0xf48000),(0x105f14000,0x59f4000,0x740000)]
F=open('Payload/SWCampus.app/SWCampus','rb')
DATA=None
def read(va,n):
    for v,p,s in SEGS:
        if v<=va<v+s:
            if va+n>v+s: n=v+s-va
            F.seek(p+(va-v)); return F.read(n)
    return None
def cf(va):
    d=read(va,32)
    if not d or len(d)<32: return None
    isa,flags,ptr,ln=struct.unpack('<QQQQ',d)
    if ln==0 or ln>4096: return None
    if flags & 0x10:
        b=read(ptr,ln*2)
        return b.decode('utf-16-le','replace') if b else None
    b=read(ptr,ln)
    return b.decode('utf-8','replace') if b else None
for a in sys.argv[1:]:
    v=int(a,16)
    r=cf(v)
    print(hex(v),'=',repr(r))
