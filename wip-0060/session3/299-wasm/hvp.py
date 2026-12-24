import sys; sys.path.insert(0,'.'); from hvt import *
for parts in ("", "f", "0", "1", "2", "3"):
    try:
        build("t/hvp.xax", parts)
    except Exception as e:
        print(parts, "ref", e); continue
    for c in sys.argv[1:]:
        r = native(c, "t/hvp.xax")
        print(repr(parts), c, r[0], r[1] if r[0] == 1 else "")
