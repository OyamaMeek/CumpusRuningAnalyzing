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
        chunk = read_at(va, 256)
        if not chunk:
            break
        idx = chunk.find(b"\x00")
        if idx >= 0:
            out += chunk[:idx]
            break
        out += chunk
        va += 256
    return out.decode("utf-8", "replace")

_cache = {}
def stub_sel(stub):
    if stub in _cache:
        return _cache[stub]
    b = read_at(stub, 12)
    w0, w1 = struct.unpack_from("<II", b, 0)[0], struct.unpack_from("<II", b, 0)[1]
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
    p = read_at(page + (((w1 >> 10) & 0xFFF) << 3), 8)
    if not p:
        return None
    name = cstr(struct.unpack_from("<Q", p, 0)[0])
    _cache[stub] = name
    return name

def fn_strings(start, end):
    blob = read_at(start, end - start)
    out = []
    for i in range(0, len(blob) - 7, 4):
        w0, w1 = struct.unpack_from("<II", blob, i)
        if (w0 & 0x9F00001F) == 0x90000000:  # adrp x0
            immhi = (w0 >> 5) & 0x7FFFF
            immlo = (w0 >> 29) & 0x3
            imm = (immhi << 2) | immlo
            if imm & 0x100000:
                imm -= 0x200000
            page = ((start + i) & ~0xFFF) + (imm << 12)
            # look ahead a few instrs for add xN, xN, #imm  or ldr xN,[xN,#imm]
            for j in range(1, 4):
                if i + j * 4 + 4 > len(blob):
                    break
                wa = struct.unpack_from("<I", blob, i + j * 4)[0]
                if (wa & 0x7F800000) == 0x11000000 or (wa & 0x7F000000) == 0x11000000:
                    sh = (wa >> 22) & 1
                    a = (wa >> 10) & 0xFFF
                    if sh:
                        a <<= 12
                    out.append((start + i, page + a))
                elif wa & 0xFFC00000 == 0xF9400000:
                    a = ((wa >> 10) & 0xFFF) << 3
                    ptr = read_at(page + a, 8)
                    if ptr:
                        out.append((start + i, struct.unpack_from("<Q", ptr, 0)[0]))
                break
    return out

mode = sys.argv[1]
if mode == "sel":
    for s in sys.argv[2:]:
        va = int(s, 16)
        print("%x  %s" % (va, stub_sel(va)))
elif mode == "str":
    for s in sys.argv[2:]:
        print("%s  %s" % (s, cstr(int(s, 16))))
elif mode == "fn":
    start = int(sys.argv[2], 16)
    end = int(sys.argv[3], 16)
    seen = set()
    for va, tgt in fn_strings(start, end):
        if tgt in seen:
            continue
        seen.add(tgt)
        txt = cstr(tgt)
        if not txt or not txt.isprintable():
            continue
        print("%x -> %s" % (va, txt))
