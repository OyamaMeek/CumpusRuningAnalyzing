
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
CF_VA=0x104e65518; CF_PA=0x04e65518; CF_SZ=0x14fc80
TEXT_VA=0x100014000; TEXT_PA=0x14000
def read(va,n):
    # search sections crudely: text, cstring, cfstring, const, ustring
    for (v,p,s) in [(0x100014000,0x14000,0x3e30bbc),(0x104001880,0x4001880,0x291397),
                    (0x104292c17,0x4292c17,0x31b9b),(0x1042c47b2,0x42c47b2,0x2c2b46),
                    (0x1045daf60,0x45daf60,0x1e9377),(0x104e65518,0x4e65518,0x14fc80),
                    (0x1049bf234,0x49bf234,0xe1340)]:
        if v<=va<v+s:
            return d[p+(va-v):p+(va-v)+n]
    return None
def cfstr(addr):
    b=read(addr,32)
    if not b: return None
    isa,flags,ptr,ln=struct.unpack('<QQQQ',b)
    utf16 = bool(flags & 0x10)
    if utf16:
        raw=read(ptr,ln*2)
        return raw.decode('utf-16-le','replace') if raw else None
    raw=read(ptr,ln+1)
    return raw.decode('utf-8','replace') if raw else None
addrs=[0x104e710c18,0x104e710bf8,0x104e710c38,0x104e710c58,0x104e710c78,0x104e710c98,0x104e710cb8,0x104e710cd8,0x104e710d18,0x104e710d38,0x104e710cf8,0x104e710d58]
for a in addrs:
    b=read(a,32)
    print('%#x flags=%#x'%(a, struct.unpack('<QQQQ',b)[1] if b else 0), repr(cfstr(a)))

