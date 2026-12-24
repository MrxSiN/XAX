import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
sys.path.insert(0, "/home/user/wt/wasm-workload/compiler/tests")
from h import *
from test_xax_recursion import _stack_group, caller, factorial_group, parity_group, program, wasm32_general_target
from xax_compiler import group_member_function
from xax_graph_builder import program_store
from xax_wasm import compile_wasm
t = wasm32_general_target()
group, objects = _stack_group(); entry, extra = caller(group_member_function(group, 0))
reader = program_store(entry, t, (*objects, *extra, group_member_function(group, 0)))
try: compile_wasm(reader, entry.cid, t.cid)
except Exception as e: print("reference", e.diagnostic.rule, e.diagnostic.entity[:8], e.diagnostic.expected, e.diagnostic.actual)
snapshot(reader, entry, t, "mv/p12.xax"); print("native", *native(sys.argv[1], "mv/p12.xax"))
