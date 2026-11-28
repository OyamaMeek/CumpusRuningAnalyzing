import struct, sys, bisect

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

# stub -> selector
stub2sel = {}
for line in open(".agent/re/stubmap.txt", encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.startswith("S "):
        continue
    _, a, n = line.split(" ", 2)
    stub2sel[int(a, 16)] = n

# internal function starts from classes.txt
fnstart = {}
for line in open(".agent/re/classes.txt", encoding="utf-8"):
    if " objc   method " in line or " objc class " in line:
        try:
            a = int(line.split(" ")[0], 16)
        except ValueError:
            continue
        if a:
            name = line.split("objc")[-1].strip()
            parts = name.split(None, 2)
            if len(parts) >= 3:
                fnstart[a] = parts[2]
            elif len(parts) == 1:
                fnstart[a] = parts[0]
fnaddrs = sorted(fnstart)

def sym(va):
    if va in stub2sel:
        return "SEL:" + stub2sel[va]
    if va in fnstart:
        return "F:" + fnstart[va]
    return None

def decode(va):
    b = read_at(va, 4)
    if not b or len(b) < 4:
        return None
    return struct.unpack_from("<I", b, 0)[0]

start = int(sys.argv[1], 16)
end = int(sys.argv[2], 16)
for va in range(start, end, 4):
    w = decode(va)
    if w is None:
        break
    note = ""
    if (w >> 26) in (0x25, 0x05):  # bl / b
        imm = w & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        tgt = va + imm * 4
        s = sym(tgt)
        if s:
            note = "  ;%s %s" % ("bl" if (w >> 26) == 0x25 else "b", s)
        elif tgt in fnstart:
            note = "  ;-> " + fnstart[tgt]
    elif (w & 0xFFC00000) == 0xF9400000:
        pass
    if note:
        print("%x  %08x%s" % (va, w, note))
