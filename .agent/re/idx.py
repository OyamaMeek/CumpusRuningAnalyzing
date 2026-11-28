import struct, sys, json, os
PATH = "Payload/SWCampus.app/SWCampus"
IDX = ".agent/re/addrrefs.tsv"
data = open(PATH, "rb").read()

def parse_sections():
    magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, res = struct.unpack("<IiiIIIII", data[:32])
    off = 32
    out = []
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack("<II", data[off:off+8])
        if cmd == 0x19:
            nsects = struct.unpack("<I", data[off+64:off+68])[0]
            so = off + 72
            for _ in range(nsects):
                seg = data[so+16:so+32].rstrip(b"\x00").decode()
                sect = data[so:so+16].rstrip(b"\x00").decode()
                addr, size, o = struct.unpack("<QQI", data[so+32:so+52])
                out.append((seg+"."+sect, addr, o, size))
                so += 80
        off += cmdsize
    return out

SECS = parse_sections()
TEXT = [s for s in SECS if s[0].endswith("__text")][0]

def build_index():
    name, base, toff, tsize = TEXT
    n = tsize // 4
    words = struct.unpack("<%dI" % n, data[toff:toff+tsize])
    cur = {}
    out = []
    for i in range(n):
        w = words[i]
        va = base + i * 4
        op = w & 0x9f00001f
        if op == 0x90000000:
            rd = w & 0x1f
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7ffff
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            cur[rd] = (va & ~0xfff) + (imm << 12)
            continue
        if (w & 0x7f800000) == 0x11000000:
            rn = (w >> 5) & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in cur:
                out.append((cur[rn] + imm12, va, 1))
        elif (w & 0xffc00000) == 0xf9400000:
            rn = (w >> 5) & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in cur:
                out.append((cur[rn] + imm12 * 8, va, 2))
    with open(IDX, "w") as f:
        for t, src, kind in out:
            f.write("%x\t%x\t%d\n" % (t, src, kind))
    print("indexed", len(out))

if not os.path.exists(IDX):
    build_index()
