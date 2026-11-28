import struct, sys

PATH = "Payload/SWCampus.app/SWCampus"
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
CFS = [s for s in SECS if s[0].endswith("__cfstring")][0]
TEXT = [s for s in SECS if s[0].endswith("__text")][0]

def read(va, n):
    return data[va - 0x100000000: va - 0x100000000 + n]

def cstr(va):
    b = read(va, 200).split(b"\x00")[0]
    return b.decode("utf-8", "replace")

def find_cfstrings(strva):
    name, addr, off, size = CFS
    res = []
    for i in range(0, size - 32, 8):
        p = struct.unpack("<Q", data[off+i:off+i+8])[0]
        if p == strva:
            res.append(addr + i - 0x10)
    return res

def adrp_table():
    name, base, toff, tsize = TEXT
    n = tsize // 4
    words = struct.unpack("<%dI" % n, data[toff:toff+tsize])
    tbl = {}
    cur = {}
    for i, w in enumerate(words):
        va = base + i*4
        if (w & 0x9f00001f) == 0x90000000:
            rd = w & 0x1f
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7ffff
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            cur[rd] = (va & ~0xfff) + (imm << 12)
        tbl[va] = dict(cur)
    return words, base, tbl

WORDS, TBASE, ATBL = adrp_table()

def find_refs(target):
    hits = []
    for i, w in enumerate(WORDS):
        va = TBASE + i*4
        m = ATBL[va]
        if (w & 0x7f800000) == 0x11000000:
            rn = (w >> 5) & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in m and m[rn] + imm12 == target:
                hits.append(va)
        elif (w & 0xffc00000) == 0xf9400000:
            rn = (w >> 5) & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in m and m[rn] + imm12*8 == target:
                hits.append(va)
    return hits

if __name__ == "__main__":
    for a in sys.argv[1:]:
        sva = int(a, 16) if a.startswith("0x") else int(a)
        print("STRING", hex(sva), repr(cstr(sva)[:50]))
        for c in find_cfstrings(sva):
            print("  cf", hex(c), "->", [hex(x) for x in find_refs(c)])
