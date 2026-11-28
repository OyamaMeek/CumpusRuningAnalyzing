import re, sys

data = open(sys.argv[1], "rb").read()
minlen = int(sys.argv[2]) if len(sys.argv) > 2 else 4
out = open(sys.argv[3], "w", encoding="utf-8")

cur = bytearray()
start = 0
for i, b in enumerate(data):
    if 0x20 <= b < 0x7f or b >= 0x80:
        if not cur:
            start = i
        cur.append(b)
    else:
        if len(cur) >= minlen:
            try:
                text = cur.decode("utf-8")
                if text.isprintable() or any(ord(c) > 0x2e80 for c in text):
                    out.write("%08x\t%s\n" % (start, text.replace("\n", "\\n")))
            except UnicodeDecodeError:
                pass
        cur = bytearray()
out.close()
