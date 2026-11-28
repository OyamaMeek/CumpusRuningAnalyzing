import struct, sys, collections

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

stub2sel = {}
for line in open(".agent/re/stubmap.txt", encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.startswith("S "):
        continue
    _, a, n = line.split(" ", 2)
    stub2sel[int(a, 16)] = n

fnstart = {}
for line in open(".agent/re/classes.txt", encoding="utf-8"):
    if " objc   method " in line or " objc class " in line:
        try:
            a = int(line.split(" ")[0], 16)
        except ValueError:
            continue
        if not a:
            continue
        parts = line.split("objc")[-1].strip().split(None, 2)
        if len(parts) >= 3:
            fnstart[a] = parts[2]
        elif len(parts) == 1:
            fnstart[a] = parts[0]
fnaddrs = sorted(fnstart)

def owner(a):
    i = bisect.bisect_right(fnaddrs, a) - 1
    if i < 0:
        return None
    return fnaddrs[i]

import bisect
addr, size, offset = sections["__text"]
blob = data[offset:offset+size]
out = []
for i in range(0, len(blob) - 3, 4):
    w = struct.unpack_from("<I", blob, i)[0]
    if (w >> 26) != 0x25:
        continue
    imm = w & 0x3FFFFFF
    if imm & 0x2000000:
        imm -= 0x4000000
    src = addr + i
    tgt = src + imm * 4
    sel = stub2sel.get(tgt)
    if sel is None:
        continue
    o = owner(src)
    out.append("%x\t%s\t%x\t%s\n" % (src, sel, o or 0, fnstart.get(o, "") if o else ""))
open(".agent/re/selcalls.tsv", "w").write("".join(out))
print("sel calls", len(out))
