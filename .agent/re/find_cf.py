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
def decode(ptr, flags, ln, chained):
    p = ptr & 0xFFFFFFFF
    raw = rd(p, ln*2 if (flags & 0x10) else max(ln,1)) or b''
    return raw.decode('utf-16-le' if (flags & 0x10) else 'utf-8', 'replace')
cfb,cfs,cfo = secs['__cfstring']
targets = {0x104036bb0:'未达标，锻炼过程存在异常', 0x104036be0:'数据达标，锻炼过程存在异常',
           0x104042790:'不达标，存在异常', 0x10404dcb0:'暂无异常数据', 0x104028dd0:'您已被查出跑步违规'}
for i in range(0, cfs, 32):
    b = d[cfo+i:cfo+i+32]
    if len(b) < 32: break
    isa, flags, ptr, ln = struct.unpack_from('<QQQQ', b, 0)
    base_p = ptr & 0xFFFFFFFF
    if base_p in targets:
        chained = (flags & 0x4) != 0 or (flags & 0x100) != 0
        print(hex(cfb+i), hex(flags), 'chained' if chained else 'inline', '->', targets[base_p])
