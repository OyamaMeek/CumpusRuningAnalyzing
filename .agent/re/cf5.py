
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
SEGS=[(0x100000000,0x0,0x4cac000),(0x104cac000,0x4cac000,0x320000),
      (0x104fcc000,0x4fcc000,0xf48000),(0x105f14000,0x59f4000,0x740000)]
def rd(va,n):
    for v,p,s in SEGS:
        if v<=va<v+s:
            o=p+(va-v)
            return d[o:o+n]
    return None
def cf(va):
    b=rd(va,32)
    if not b: return '<unmapped %#x>'%va
    isa,flags,ptr,ln=struct.unpack('<QQQQ',b)
    u16=bool(flags&0x10)
    n=ln*2 if u16 else ln+1
    raw=rd(ptr,n)
    if raw is None:
        raw=rd(ptr&0xffffffff,n)
    if raw is None: return '<ptr %#x flags=%#x>'%(ptr,flags)
    return raw.decode('utf-16-le' if u16 else 'utf-8','replace')
for a in (0x104e71b58,0x104e71b98,0x104e71bd8,0x104e71b38,0x104e71b78,0x104e71bb8,0x104e71c18,0x104e71c38,0x104e71c78,0x104e71cb8):
    print('%#x %r'%(a, cf(a)))

