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
    b = b""
    while True:
        chunk = read_at(va + len(b), 1)
        if not chunk or chunk == b"\x00":
            break
        b += chunk
    return b.decode("utf-8", "replace")

# stub 0x103f53e80: adrp x1,#page ; ldr x1,[x1,#off]
def stub_selref(stub):
    b = read_at(stub, 12)
    w0, w1, w2 = struct.unpack_from("<III", b, 0)
    immhi = (w0 >> 5) & 0x7FFFF
    immlo = (w0 >> 29) & 0x3
    adrp_imm = (immhi << 2) | immlo
    if adrp_imm & 0x100000:
        adrp_imm -= 0x200000
    page = (stub & ~0xFFF) + (adrp_imm << 12)
    ldr_off = ((w1 >> 10) & 0xFFF) << 3
    selref_va = page + ldr_off
    p = read_at(selref_va, 8)
    ptr = struct.unpack_from("<Q", p, 0)[0]
    return selref_va, ptr

if __name__ == "__main__":
    for s in sys.argv[1:]:
        va = int(s, 16)
        selref, ptr = stub_selref(va)
        print("%x -> selref %x -> %x = %s" % (va, selref, ptr, cstr(ptr)))
