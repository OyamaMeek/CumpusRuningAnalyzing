import struct
exec(open(".agent/re/dump.py").read().split("mode = sys.argv[1]")[0])
names = set()
for stub in range(0x103e571e0, 0x103e571e0 + 0x1aa6a0, 16):
    n = stub_sel(stub)
    if n:
        names.add((n, stub))
import re
pat = re.compile(sys.argv[1], re.I)
for n, stub in sorted(names):
    if pat.search(n):
        print("%x  %s" % (stub, n))
