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

def decode_stub(stub):
    b = read_at(stub, 12)
    if not b or len(b) < 12:
        return None
    w0, w1, _w2 = struct.unpack_from("<III", b, 0)
    if (w0 & 0x9F00001F) != 0x90000001:
        return None
    immhi = (w0 >> 5) & 0x7FFFF
    immlo = (w0 >> 29) & 0x3
    imm = (immhi << 2) | immlo
    if imm & 0x100000:
        imm -= 0x200000
    page = (stub & ~0xFFF) + (imm << 12)
    if (w1 & 0xFFC00000) != 0xF9400000:
        return None
    ldr_off = ((w1 >> 10) & 0xFFF) << 3
    p = read_at(page + ldr_off, 8)
    if not p:
        return None
    return struct.unpack_from("<Q", p, 0)[0]

def build_stub_map():
    addr, size, offset = sections["__objc_stubs"]
    m = {}
    for i in range(0, size, 4):
        va = addr + i
        ptr = decode_stub(va)
        if ptr is None:
            continue
        name = cstr(ptr)
        if name and name not in ("", "\x00"):
            m.setdefault(name, []).append(va)
    return m

if __name__ == "__main__":
    m = build_stub_map()
    print("stubs decoded: %d, distinct selectors: %d" % (sum(len(v) for v in m.values()), len(m)), file=sys.stderr)
    want = {}
    for name in sys.argv[1:]:
        for va in m.get(name, []):
            want[va] = name
    print("target stubs: %d" % len(want), file=sys.stderr)
    addr, size, offset = sections["__text"]
    blob = data[offset:offset+size]
    for i in range(0, len(blob) - 3, 4):
        w = struct.unpack_from("<I", blob, i)[0]
        if (w >> 26) != 0x25:
            continue
        imm = w & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        src = addr + i
        tgt = src + imm * 4
        if tgt in want:
            print("call %x  via  %s" % (src, want[tgt]))
