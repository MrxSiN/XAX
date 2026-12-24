import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
exec(open("/tmp/claude-0/s/814335570761/scratchpad/k-wasm/neg.py").read().split("target = plain_target")[0])
target = plain_target((O.BIT_XOR, O.INT_TRUNCATE, O.INT_ZERO_EXTEND))
for n, m in ((30, 1), (31, 1), (32, 1), (33, 1), (40, 1), (100, 1), (2, 31), (2, 32), (2, 33), (33, 33), (32, 32)):
    main, objects = many(n, m)
    show("many %d->%d" % (n, m), main, objects, target)
