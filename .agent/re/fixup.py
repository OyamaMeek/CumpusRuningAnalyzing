
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
ncmds=struct.unpack_from('<I',d,16)[0]; off=32
fixoff=None; fixsize=0; sections=[]
for _ in range(ncmds):
    cmd,cs=struct.unpack_from('<II',d,off)
    if cmd==0x80000034:  # LC_DYLD_CHAINED_FIXUPS
        fixoff,fixsize=struct.unpack_from('<II',d,off+8)
    if cmd==0x19:
        n=struct.unpack_from('<I',d,off+64)[0]; so=off+72
        for _i in range(n):
            nm=d[so:so+16].rstrip(bytes([0])).decode()
            a,s,o=struct.unpack_from('<QQI',d,so+32)
            sections.append((nm,a,s,o)); so+=80
    off+=cs
print('chained fixups at', hex(fixoff or 0), 'size', fixsize)
if fixoff:
    starts_off,=struct.unpack_from('<I',d,fixoff+4)
    so=fixoff+starts_off
    seg_count,=struct.unpack_from('<I',d,so)
    print('seg_count',seg_count)
    for i in range(seg_count):
        seg_info_off,=struct.unpack_from('<I',d,so+4+i*4)
        eo=so+seg_info_off
        size,page_size,ptrs_fmt,segi_off,ptrc=struct.unpack_from('<IHHQH',d,eo)
        fmt=ptrs_fmt & 0xffff
        if fmt==6: name='ARM64E'
        elif fmt==2: name='PTR_64'
        elif fmt==3: name='PTR_32'
        elif fmt==1: name='ARM64E_OFFSET'
        elif fmt==4: name='PTR_32_CACHE'
        elif fmt==5: name='PTR_32_FIRMWARE'
        elif fmt==7: name='PTR_64_OFFSET'
        elif fmt==9: name='ARM64E_USERLAND'
        elif fmt==12: name='ARM64E_USERLAND24'
        else: name=fmt
        print(i,'size',hex(size),'page',hex(page_size),'fmt',name,'ptr_count',ptrc)

