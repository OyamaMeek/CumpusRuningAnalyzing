import struct, sys

path = "Payload/SWCampus.app/SWCampus"
data = open(path, "rb").read()
ncmds = struct.unpack_from("<I", data, 16)[0]
off = 32
sections = {}
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", data, off)
    if cmd == 0x19:
        nsects = struct.unpack_from("<I", data, off + 64)[0]
        so = off + 72
        for _i in range(nsects):
            sname = data[so:so+16].rstrip(b"\x00").decode()
            addr, size, offset = struct.unpack_from("<QQI", data, so+32)
            sections.setdefault(sname, (addr, size, offset))
            so += 80
    off += cmdsize

def read_at(va, n):
    for sname, (addr, size, offset) in sections.items():
        if addr <= va < addr + size:
            fo = offset + (va - addr)
            return data[fo:fo+n]
    return None

def cstr(va):
    out = bytearray()
    while True:
        chunk = read_at(va + len(out), 64)
        if not chunk:
            break
        idx = chunk.find(b"\x00")
        if idx >= 0:
            out += chunk[:idx]
            break
        out += chunk
    return out.decode("utf-8", "replace")

addr, size, offset = sections["__objc_stubs"]
lines = []
for i in range(0, size, 4):
    va = addr + i
    b = read_at(va, 12)
    if not b or len(b) < 12:
        continue
    w0, w1 = struct.unpack_from("<II", b, 0)
    if (w0 & 0x9F00001F) != 0x90000001:
        continue
    immhi = (w0 >> 5) & 0x7FFFF
    immlo = (w0 >> 29) & 0x3
    imm = (immhi << 2) | immlo
    if imm & 0x100000:
        imm -= 0x200000
    page = (va & ~0xFFF) + (imm << 12)
    if (w1 & 0xFFC00000) != 0xF9400000:
        continue
    p = read_at(page + (((w1 >> 10) & 0xFFF) << 3), 8)
    if not p:
        continue
    name = cstr(struct.unpack_from("<Q", p, 0)[0])
    if name:
        lines.append("S %x %s\n" % (va, name))

open(".agent/re/stubmap.txt", "w").write("".join(lines))
print("stubs", len(lines))
