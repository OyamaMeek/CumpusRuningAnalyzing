
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
SEC=[(0x100014000,0x14000,0x3e30bbc),(0x104001880,0x4001880,0x291397),
     (0x104292c17,0x4292c17,0x31b9b),(0x1042c47b2,0x42c47b2,0x2c2b46),
     (0x1045daf60,0x45daf60,0x1e9377),(0x104e65518,0x4e65518,0x14fc80),
     (0x1049bf234,0x49bf234,0xe1340),(0x104cb36f0,0x4cb36f0,0x1b1e28)]
def off(va):
    for v,p,s in SEC:
        if v<=va<v+s: return p+(va-v)
    return None
def rd(va,n):
    o=off(va)
    return d[o:o+n] if o is not None else None
def cfstr(addr):
    b=rd(addr,32)
    if not b: return '<unmapped %#x>'%addr
    isa,flags,ptr,ln=struct.unpack('<QQQQ',b)
    u16 = bool(flags & 0x10)
    n=ln*2 if u16 else ln+1
    raw=rd(ptr & 0xffffffff, n) or rd(ptr,n)
    if raw is None: return '<ptr %#x unmapped flags=%#x>'%(ptr,flags)
    return raw.decode('utf-16-le' if u16 else 'utf-8','replace')
for a in [0x104e71c18,0x104e71bf8,0x104e71c38,0x104e71c58,0x104e71c78,0x104e71c98,0x104e71cb8,0x104e71cd8,0x104e71cf8,0x104e71d18,0x104e71d38,0x104e71d58]:
    print('%#010x  %r'%(a, cfstr(a)))

