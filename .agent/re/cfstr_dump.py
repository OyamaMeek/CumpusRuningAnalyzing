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
# constants
for va in (0x1045dbef8,0x1045dbf00,0x1045dbdf8,0x1045dbe00):
    b=rd(va,8)
    if b: print(hex(va), struct.unpack('<d',b)[0])
# CFStrings in map controller: read 32-byte cfstring entries where ptr -> object
cfb,cfs,cfo=secs['__cfstring']
def cf_at(va):
    b=rd(va,32)
    if not b or len(b)<32: return None
    isa,flags,ptr,ln=struct.unpack('<QQQQ',b,0)
    return isa,flags,ptr,ln
def cstr_of_cf(va):
    r=cf_at(va)
    if not r: return None
    isa,flags,ptr,ln=r
    p=ptr&0xFFFFFFFF
    if flags & 0x20:  # utf16
        raw=rd(p,ln*2)
        return raw.decode('utf-16-le','replace') if raw else None
    raw=rd(p,ln)
    return raw.decode('utf-8','replace') if raw else None
for va in (0x104e7607f8,0x104e760818,0x104e760838,0x104e760858):
    print(hex(va), cf_at(va), repr(cstr_of_cf(va)))
