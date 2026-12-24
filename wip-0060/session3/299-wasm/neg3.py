import sys
exec(open("/tmp/claude-0/s/814335570761/scratchpad/k-wasm/neg.py").read().split("target = plain_target")[0])
target = plain_target((O.BIT_XOR, O.INT_TRUNCATE, O.INT_ZERO_EXTEND))
for n, m in ((60,1),(61,1),(30,31),(31,31)):
    main, objects = many(n, m)
    reader = program_store(main, target, tuple({o.cid: o for o in objects}.values()))
    snapshot(reader, main, target, "mv/neg.xax")
    st, out = native(sys.argv[1], "mv/neg.xax")
    print(n, m, st, len(out) if st == 0 else "")
