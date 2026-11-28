import struct, sys

path = "Payload/SWCampus.app/SWCampus"
data = open(path, "rb").read()
ncmds = struct.unpack_from("<I", data, 16)[0]

off = 32
sections = []
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", data, off)
    if cmd == 0x19:
        so = off + 72
        nsects = struct.unpack_from("<I", data, off + 64)[0]
        for _i in range(nsects):
            sname = data[so:so+16].rstrip(b"\x00").decode()
            addr, size, offset = struct.unpack_from("<QQI", data, so+32)
            sections.append((sname, addr, size, offset))
            so += 80
    off += cmdsize

want = set(int(x, 16) for x in sys.argv[1:])
total = 0
for sname, addr, size, offset in sections:
    if sname not in ("__text", "__objc_stubs", "__stubs"):
        continue
    blob = data[offset:offset+size]
    for i in range(0, len(blob) - 3, 4):
        w = struct.unpack_from("<I", blob, i)[0]
        op = w >> 26
        if op != 0x25:
            continue
        total += 1
        imm = w & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        src = addr + i
        tgt = src + imm * 4
        if tgt in want:
            print("bl %x -> %x" % (src, tgt))
print("total bl:", total, file=sys.stderr)
