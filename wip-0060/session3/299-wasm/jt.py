# scratch: jsonmin on wasm32-wasi against reference_jsonmin (usage: python3 jt.py <module> <mode: file|pipe> [quick])
import sys, random, subprocess, os, time
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import RUN
sys.path.insert(0, "/home/user/wt/wasm-workload/compiler/tests")
import test_jsonmin as T
from benchmarks.jsonmin import CAPACITY, EXIT_OK, EXIT_INVALID, EXIT_TOO_LARGE, MAX_DEPTH, benchmark_document, reference_jsonmin
module, mode = sys.argv[1], sys.argv[2]
FLAGS = os.environ.get("NODE_FLAGS", "--no-turbo-fast-api-calls").split()
def run(data):
    if mode == "pipe":
        r = subprocess.run(["node", "--no-warnings", *FLAGS, "-e", RUN, module], input=data, capture_output=True, timeout=600)
        return r.returncode, r.stdout, r.stderr
    open("jt.in", "wb").write(data)
    with open("jt.in", "rb") as i, open("jt.out", "wb") as o, open("jt.err", "wb") as e:
        r = subprocess.run(["node", "--no-warnings", *FLAGS, "-e", RUN, module], stdin=i, stdout=o, stderr=e, timeout=600)
    return r.returncode, open("jt.out", "rb").read(), open("jt.err", "rb").read()
def check(label, inputs):
    bad = 0; kinds = [0, 0, 0]
    for data in inputs:
        expected = reference_jsonmin(data)
        got = run(data)
        kinds[expected[0]] += 1
        if got != expected:
            bad += 1
            print("MISMATCH", label, data[:80], len(data), got[0], got[1][:80], got[2][:200], "expected", expected[0], expected[1][:80], expected[2])
            if bad > 4: break
    print(label, len(inputs), "inputs; accepted %d invalid %d too large %d; mismatches %d" % (*kinds, bad), flush=True)
rng = random.Random(7)
corpus = [benchmark_document(rng.randrange(50, 3000), seed=s) for s in range(12)]
check("cases", list(T.CASES))
check("generated", corpus + [m for d in corpus for m in T._mutations(rng, d, 12)])
if len(sys.argv) < 4:
    big = benchmark_document(8 << 20)
    check("large", [big, big[:-3], big + b"x"])
    check("limits", [b" " * (CAPACITY - 1) + b"0", b" " * (CAPACITY + 1), b" " * CAPACITY, b"[" * MAX_DEPTH + b"]" * MAX_DEPTH,
                     b"[" * (MAX_DEPTH + 1) + b"]" * (MAX_DEPTH + 1), b"[" * 100000, b'"' + b"a" * (3 << 20) + b'"'])
