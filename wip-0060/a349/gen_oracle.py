#!/usr/bin/env python3
# scratch generator for the oracle batch: two straight-line XAX functions (value and trap code of operations 79..95)
# written as native view text, then splices into F60/F0/F88/F53 views.
class F:
    def __init__(s, params):
        s.lines = []; s.n = 0; s.consts = {}
        s.params = params
    def node(s, text):
        name = 'N%d' % s.n; s.n += 1; s.lines.append('%s %s' % (name, text)); return name
    def c(s, v):
        if v not in s.consts: s.consts[v] = s.node('constant %d -> T0' % v)
        return s.consts[v]
    def op(s, o, a, b): return s.node('%s %s %s -> T0' % (o, a, b))
    def cmp(s, a, b, p):
        t = s.node('int.compare %s %s -> T1 [%d]' % (a, b, p))
        return s.node('int.zero.extend %s -> T0' % t)
    def add(s, a, b): return s.op('add.wrap', a, b)
    def sub(s, a, b): return s.op('sub.wrap', a, b)
    def mul(s, a, b): return s.op('mul.wrap', a, b)
    def and_(s, a, b): return s.op('bit.and', a, b)
    def or_(s, a, b): return s.op('bit.or', a, b)
    def xor(s, a, b): return s.op('bit.xor', a, b)
    def div(s, a, b): return s.op('udiv', a, b)
    def rem(s, a, b): return s.op('urem', a, b)
    def eq(s, a, b): return s.cmp(a, b, 1)
    def ne(s, a, b): return s.cmp(a, b, 2)
    def lt(s, a, b): return s.cmp(a, b, 3)
    def not_(s, x): return s.sub(s.c(1), x)
    def sel(s, cond, a, b):  # cond in {0,1}: a if cond else b
        return s.xor(b, s.mul(s.xor(a, b), cond))
    def nz_or_one(s, x): return s.add(x, s.eq(x, s.c(0)))

def semantics(f, op, a, b, m):
    """value and code of every new operation on the masked operands a, b of width mask m."""
    S = f.sub(m, f.div(m, f.c(2)))                       # sign bit 2^(N-1)
    Smax = f.sub(S, f.c(1))
    sa = f.ne(f.and_(a, S), f.c(0)); sb = f.ne(f.and_(b, S), f.c(0))
    r_add = f.and_(f.add(a, b), m); r_sub = f.and_(f.sub(a, b), m); r_mul = f.and_(f.mul(a, b), m)
    o_uadd = f.lt(r_add, a)
    o_usub = f.lt(a, b)
    o_umul = f.and_(f.ne(a, f.c(0)), f.ne(f.div(r_mul, f.nz_or_one(a)), b))
    o_sadd = f.ne(f.and_(f.and_(f.xor(a, r_add), f.xor(b, r_add)), S), f.c(0))
    o_ssub = f.ne(f.and_(f.and_(f.xor(a, b), f.xor(a, r_sub)), S), f.c(0))
    ma = f.sel(sa, f.and_(f.sub(f.c(0), a), m), a)       # magnitudes as unsigned values
    mb = f.sel(sb, f.and_(f.sub(f.c(0), b), m), b)
    um = f.and_(f.mul(ma, mb), m)
    uovf = f.and_(f.ne(ma, f.c(0)), f.ne(f.div(um, f.nz_or_one(ma)), mb))
    neg = f.xor(sa, sb)
    o_smul = f.or_(uovf, f.lt(f.add(Smax, neg), um))
    u_lim = lambda: m
    s_lim_a = f.sel(sa, S, Smax)
    s_lim_neg = f.sel(neg, S, Smax)
    qm = f.div(ma, f.nz_or_one(mb)); rm = f.rem(ma, f.nz_or_one(mb))
    q = f.sel(neg, f.and_(f.sub(f.c(0), qm), m), qm)
    rr = f.sel(sa, f.and_(f.sub(f.c(0), rm), m), rm)
    bz = f.eq(b, f.c(0))
    q_ovf = f.and_(f.eq(a, S), f.eq(b, m))
    two = f.c(2)
    values = {79: r_add, 80: r_add, 81: r_sub, 82: r_sub, 83: r_mul, 84: r_mul,
              85: f.sel(o_uadd, m, r_add), 86: f.sel(o_sadd, s_lim_a, r_add),
              87: f.sel(o_usub, f.c(0), r_sub), 88: f.sel(o_ssub, s_lim_a, r_sub),
              89: f.sel(o_umul, m, r_mul), 90: f.sel(o_smul, s_lim_neg, r_mul),
              91: q, 92: rr, 93: r_add, 94: r_sub, 95: r_mul}
    codes = {79: f.mul(o_uadd, two), 80: f.mul(o_sadd, two), 81: f.mul(o_usub, two), 82: f.mul(o_ssub, two),
             83: f.mul(o_umul, two), 84: f.mul(o_smul, two),
             91: f.sel(bz, f.c(1), f.mul(q_ovf, two)), 92: bz}
    return values, codes

def function(which):
    f = F(4)
    values, codes = semantics(f, 'P0', 'P1', 'P2', 'P3')
    table = values if which == 'value' else codes
    total = f.c(0)
    for k, v in table.items():
        total = f.add(total, f.mul(v, f.eq('P0', f.c(k))))
    return '(T0,T0,T0,T0)->(T0)\nB0(P0:T0,P1:T0,P2:T0,P3:T0)\n' + '\n'.join(f.lines) + '\nret %s\nT0 bits64\nT1 bits1\nend\n' % total
