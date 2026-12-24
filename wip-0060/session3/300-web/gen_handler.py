"""Scratch: write web-jsonmin.batch, one native batch over wasm-jsonmin.xax (not committed)."""
import sys

sys.path[:0] = ['/home/user/wt/browser-workload/compiler/reference', '/home/user/wt/browser-workload/compiler/src']
import xax_compiler as x  # object bytes of declarations only
from pathlib import Path
from xax_web import web_api

SOURCE = '/home/user/wt/browser-workload/compiler/bootstrap/evolution/native/0060/wasm-jsonmin.xax'
store = x.StoreReader(Path(SOURCE).read_bytes())
held = set(store.object_cids)
api = web_api()
b8, b32 = x.bits_type(8), x.bits_type(32)
rw = x.pointer_type(b8, x.Permission.READ_WRITE, 1, space=2)
rd = x.pointer_type(b8, x.Permission.READ, 1, space=2)
mem, page = x.memory_effect_type(), api.page_effect


def web(name, inputs, outputs):
    return x.foreign_function_symbol(b'xax-web-v1', name, inputs, outputs, abi=b'wasm32-import')


copy = web(b'body_text_copy', (rw, b32, page, mem), (b32, page, mem))
set_text = web(b'set_body_text', (rd, b32, page, mem), (page, mem))
click = api.body_on_click
base = x.wasm32_browser_target()
# The browser profile's operations plus heap.view (61) and rotate.right (63), which the parser needs.
target = x.wasm32_general_target(x.WASM32_BROWSER_IDENTITY, tuple(sorted(set(
    op for op in (x.Operation.CALL_FOREIGN, x.Operation.POINTER_ADDRESS, x.Operation.BIT_XOR, x.Operation.BIT_AND,
                  x.Operation.BIT_OR, x.Operation.UDIV, x.Operation.UREM, x.Operation.INT_TRUNCATE,
                  x.Operation.INT_ZERO_EXTEND, x.Operation.FUNCTION_ADDRESS, x.Operation.HEAP_VIEW,
                  x.Operation.ROTATE_RIGHT)))))

# Type aliases: name -> (form text, cid)
T = {
    'page': page, 'mem': mem, 'u64': x.bits_type(64), 'u32': b32, 'u8': b8, 'u1': x.bits_type(1),
    'ptr': rw, 'rdptr': rd, 'sp': api.bytes_rw, 'so': x.stack_owner_type(), 'entry': api.event_entry,
}
COMMIT = '8e00c0f7aad9510eef1ddfbe387cae3167bc04773b429a1fe181aab2753bea5d'
FREE_IN = '93a310eb44bab59de9208feaaf875f6dbff56d43076ad7c50de5a4f2864616be'
FREE_OUT = '067f82f28efc9c090cf39e609bdba7d3087ebef2af8234c0c184233ebbbe2478'
# types of the parser signature, as the store's own views name them
RAW = {
    'owner': 'form4 933b152d7a3ae1cbd182fd6ece7825ad5a2536c7395b404382763b99acb94833',
    'iv': 'form4 717994e8ea8a4ae91bf89865cfe2e623de63ff1d188c8fa920bbed77bfd8e8f5',
    'ov': 'form4 22705e2c759099f0068cf8d2d1782e5dde99a0713d3ce97bbd6988a2521e2373',
}


def form(name):
    if name in RAW:
        return RAW[name]
    obj = T[name]
    if obj.body[0] == 1:
        return f'bits{obj.body[1]}'
    return f'form{obj.body[0]} {obj.cid.hex()}'


class Fn:
    def __init__(self, signature):
        self.signature = signature
        self.types = []
        self.blocks = []
        self.node = 0
        self.param = 0
        self.env = {}

    def t(self, name):
        if name not in self.types:
            self.types.append(name)
        return f'T{self.types.index(name)}'

    def block(self, label, params):
        items = []
        env = {}
        for name, type_ in params:
            env[name] = (f'P{self.param}', type_)
            items.append(f'P{self.param}:{self.t(type_)}')
            self.param += 1
        self.env = env
        self.blocks.append([label, items, [], None])

    def v(self, name):
        return self.env[name][0]

    def op(self, line, results, types):
        """results: names bound to the node's results, in order."""
        n = f'N{self.node}'
        self.node += 1
        text = f'{n} {line}'
        if types:
            text += ' -> ' + ','.join(self.t(t) for t in types)
        self.blocks[-1][2].append(text)
        for k, (name, type_) in enumerate(zip(results, types)):
            if name:
                self.env[name] = (n if k == 0 else f'{n}.R{k}', type_)
        return n

    def const(self, name, value, type_='u32'):
        return self.op(f'constant {value}', [name], [type_])

    def term(self, kind, *targets):
        self.blocks[-1][3] = (kind, targets, dict(self.env))

    def render(self, name):
        labels = {b[0]: i for i, b in enumerate(self.blocks)}
        params = {b[0]: self.plists[b[0]] for b in self.blocks}
        out = [f'define @{name}', self.signature]
        for label, items, nodes, term in self.blocks:
            out.append(f'B{labels[label]}(' + ','.join(items) + ')')
            out.extend(nodes)
            kind, targets, env = term

            def edge(target):
                if isinstance(target, str):
                    target = (target, {})
                dest, renames = target
                args = [env[renames.get(p, p)][0] for p, _t in params[dest]]
                return f'B{labels[dest]}(' + ','.join(args) + ')'

            if kind == 'br':
                out.append('br ' + edge(targets[0]))
            elif kind == 'cbr':
                cond, yes, no = targets
                out.append(f'cbr {env[cond][0]} {edge(yes)} {edge(no)}')
            else:
                out.append('ret ' + ' '.join(env[v][0] for v in targets))
        for i, type_ in enumerate(self.types):
            out.append(f'T{i} {form(type_)}')
        out.append('end')
        return '\n'.join(out)


LIVE = [('page', 'page'), ('so1', 'so'), ('so2', 'so'), ('ip', 'ptr'), ('iv', 'iv'), ('im', 'mem'), ('op', 'ptr'), ('ov', 'ov'), ('om', 'mem')]
VIEWS = ['ip', 'iv', 'im', 'op', 'ov', 'om']
VIEW_TYPES = ['ptr', 'iv', 'mem', 'ptr', 'ov', 'mem']
MESSAGE = b'jsonmin: invalid JSON at byte '


def handler():
    f = Fn('(T0)->(T0)')
    plists = {
        'entry': [('page', 'page')],
        'large': LIVE,
        'parse': LIVE + [('n', 'u32')],
        'failed': LIVE + [('n', 'u32'), ('state', 'u64')],
        'parsed': LIVE + [('n', 'u32'), ('state', 'u64')],
        'invalid': LIVE + [('where', 'u32')],
        'count': LIVE + [('where', 'u32'), ('scan', 'u32'), ('digits', 'u32')],
        'more': LIVE + [('where', 'u32'), ('scan', 'u32'), ('digits', 'u32')],
        'counted': LIVE + [('where', 'u32'), ('digits', 'u32')],
        'digit': LIVE + [('k', 'u32'), ('value', 'u32'), ('digits', 'u32')],
        'emit': LIVE + [('k', 'u32'), ('value', 'u32'), ('digits', 'u32')],
        'ended': LIVE + [('digits', 'u32')],
        'valid': LIVE + [('where', 'u32')],
        'write': LIVE + [('length', 'u32')],
    }
    f.plists = plists

    def block(label):
        f.block(label, plists[label])

    block('entry')
    f.op('stack.alloc', ['sp1', 'so1', 'sm1'], ['sp', 'so', 'mem'])
    f.blocks[-1][2][-1] += ' [1,1]'
    f.op('stack.alloc', ['sp2', 'so2', 'sm2'], ['sp', 'so', 'mem'])
    f.blocks[-1][2][-1] += ' [1,1]'
    for which, extent, raw, ptr, view, memory, source in (('1', 17825793, 'r1', 'ip', 'iv', 'im', 'sm1'), ('2', 16777217, 'r2', 'op', 'ov', 'om', 'sm2')):
        f.const('size' + which, extent, 'u64')
        f.op(f'call.foreign entity={COMMIT} {f.v("size" + which)} {f.v(source)}', [raw, raw + 'o', raw + 'm'], ['ptr', 'owner', 'mem'])
        f.op(f'heap.view {f.v(raw)} {f.v(raw + "o")} {f.v(raw + "m")}', [ptr, view, memory], ['ptr', view, 'mem'])
        f.blocks[-1][2][-1] += f' [{extent},1]'
    f.const('capacity', 16777216)
    f.op(f'call.foreign entity=@copy {f.v("ip")} {f.v("capacity")} {f.v("page")} {f.v("im")}', ['n', 'page', 'im'], ['u32', 'page', 'mem'])
    f.const('limit', 16777216)
    f.op(f'int.compare {f.v("n")} {f.v("limit")}', ['big'], ['u1'])
    f.blocks[-1][2][-1] += ' [5]'
    f.term('cbr', 'big', 'large', 'parse')

    block('large')  # input above capacity (status 2 natively): an empty page
    f.const('length', 0)
    f.term('br', 'write')

    block('parse')
    f.const('depth', 0)
    f.const('zero', 0, 'u64')
    f.op(f'call.direct entity=ff71d82d8b99e81ea53433f88ece146ac591a8b6dfaad57d5b486ce477c51439 {f.v("depth")} {f.v("zero")} ' + ' '.join(f.v(v) for v in VIEWS), ['state', *VIEWS], ['u64', *VIEW_TYPES])
    f.op(f'rotate.right {f.v("state")}', ['rot'], ['u64'])
    f.blocks[-1][2][-1] += ' [32]'
    f.op(f'int.truncate {f.v("rot")}', ['high'], ['u32'])
    f.const('error', 4294967295)
    f.op(f'int.compare {f.v("high")} {f.v("error")}', ['bad'], ['u1'])
    f.blocks[-1][2][-1] += ' [1]'
    f.term('cbr', 'bad', 'failed', 'parsed')

    block('failed')
    f.op(f'int.truncate {f.v("state")}', ['where'], ['u32'])
    f.term('br', 'invalid')

    block('parsed')
    f.op(f'call.direct entity=F1 {f.v("state")} ' + ' '.join(f.v(v) for v in VIEWS), ['after', *VIEWS], ['u64', *VIEW_TYPES])
    f.op(f'int.truncate {f.v("after")}', ['position'], ['u32'])
    f.op(f'rotate.right {f.v("after")}', ['rot'], ['u64'])
    f.blocks[-1][2][-1] += ' [32]'
    f.op(f'int.truncate {f.v("rot")}', ['length'], ['u32'])
    f.op(f'int.compare {f.v("position")} {f.v("n")}', ['trailing'], ['u1'])
    f.blocks[-1][2][-1] += ' [2]'
    f.term('cbr', 'trailing', ('invalid', {'where': 'position'}), ('valid', {'where': 'length'}))

    def store_byte(offset, value):
        f.op(f'checked.store.bits.le {f.v("op")} {f.v(offset)} {f.v(value)} {f.v("om")}', ['om'], ['mem'])
        f.blocks[-1][2][-1] += ' [1,1]'

    block('invalid')
    for offset, byte in enumerate(MESSAGE):
        f.const('o', offset)
        f.const('b', byte, 'u8')
        store_byte('o', 'b')
    f.const('one', 1)
    f.term('br', ('count', {'scan': 'where', 'digits': 'one'}))

    block('count')
    f.const('ten', 10)
    f.op(f'int.compare {f.v("scan")} {f.v("ten")}', ['ge'], ['u1'])
    f.blocks[-1][2][-1] += ' [6]'
    f.term('cbr', 'ge', 'more', 'counted')

    block('more')
    f.const('ten', 10)
    f.op(f'udiv {f.v("scan")} {f.v("ten")}', ['scan'], ['u32'])
    f.const('one', 1)
    f.op(f'add.wrap {f.v("digits")} {f.v("one")}', ['digits'], ['u32'])
    f.term('br', 'count')

    block('counted')
    f.term('br', ('digit', {'k': 'digits', 'value': 'where'}))

    block('digit')
    f.const('zero', 0)
    f.op(f'int.compare {f.v("k")} {f.v("zero")}', ['left'], ['u1'])
    f.blocks[-1][2][-1] += ' [2]'
    f.term('cbr', 'left', 'emit', 'ended')

    block('emit')
    f.const('one', 1)
    f.op(f'sub.wrap {f.v("k")} {f.v("one")}', ['k'], ['u32'])
    f.const('ten', 10)
    f.op(f'urem {f.v("value")} {f.v("ten")}', ['rem'], ['u32'])
    f.const('ascii0', 48)
    f.op(f'add.wrap {f.v("rem")} {f.v("ascii0")}', ['code'], ['u32'])
    f.op(f'int.truncate {f.v("code")}', ['byte'], ['u8'])
    f.const('base', len(MESSAGE))
    f.op(f'add.wrap {f.v("k")} {f.v("base")}', ['at'], ['u32'])
    store_byte('at', 'byte')
    f.const('ten', 10)
    f.op(f'udiv {f.v("value")} {f.v("ten")}', ['value'], ['u32'])
    f.term('br', 'digit')

    block('ended')
    f.const('base', len(MESSAGE))
    f.op(f'add.wrap {f.v("digits")} {f.v("base")}', ['end'], ['u32'])
    f.const('newline', 10, 'u8')
    store_byte('end', 'newline')
    f.const('one', 1)
    f.op(f'add.wrap {f.v("end")} {f.v("one")}', ['length'], ['u32'])
    f.term('br', 'write')

    block('valid')
    f.const('newline', 10, 'u8')
    store_byte('where', 'newline')
    f.const('one', 1)
    f.op(f'add.wrap {f.v("where")} {f.v("one")}', ['length'], ['u32'])
    f.term('br', 'write')

    block('write')
    f.op(f'pointer.cast {f.v("op")}', ['readable'], ['rdptr'])
    f.op(f'call.foreign entity=@set {f.v("readable")} {f.v("length")} {f.v("page")} {f.v("om")}', ['page', 'om'], ['page', 'mem'])
    f.op(f'call.foreign entity={FREE_IN} {f.v("ip")} {f.v("iv")} {f.v("im")}', ['r1', 'm1'], ['u64', 'mem'])
    f.op(f'call.foreign entity={FREE_OUT} {f.v("op")} {f.v("ov")} {f.v("om")}', ['r2', 'm2'], ['u64', 'mem'])
    f.term('ret', 'page')
    return f.render('run')


def obj(name, o):
    refs = ''.join(' ' + c.hex() for c in o.references)
    return f'define @{name}\nobject {int(o.kind)} 0x{o.body.hex()}{refs}\nend'


def main():
    out = ['R ' + store.root_cid.hex(), 'F0']
    for name, o in (('rdptr', rd), ('page', page), ('bytes', api.bytes_rw), ('entry_code', api.event_entry_code),
                    ('entry', api.event_entry), ('u1', x.bits_type(1)), ('so', x.stack_owner_type())):
        if o.cid not in held:
            out.append(obj(name, o))
    out += [obj('copy', copy), obj('set', set_text), obj('click', click), obj('browser', target)]
    out.append(handler())
    start = ['define @start', '(T0)->(T0)', 'B0(P0:T0)', 'N0 function.address entity=@run -> T1',
             'N1 call.foreign entity=@click N0 P0 -> T0', 'ret N1', f'T0 {form("page")}', f'T1 {form("entry")}', 'end']
    out.append('\n'.join(start))
    old = [c for c in store.object_cids if store.get(c).kind == x.Kind.TARGET and b'wasm32-wasi-v1\x01' in store.get(c).body]
    assert len(old) == 1
    out.append(f'replace {old[0].hex()} @browser')
    out.append('replace F0 @start')
    sys.stdout.write('\n'.join(out) + '\n')


main()
