// OI-27 release-only independent checker for the bounded M11/M14 bootstrap subset, with constant and package objects
// (ADR-502). Semantic mode rejects everything outside that subset. Read mode decodes every object kind (ADR-555).
// It deliberately shares no Python implementation code with the primary seed.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
)

const (
	cidSize        = 32
	chunkLen       = 1024
	blockLen       = 64
	flagChunkStart = 1
	flagChunkEnd   = 2
	flagParent     = 4
	flagRoot       = 8
)

var iv = [8]uint32{0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19}
var perm = [16]int{2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8}

type b3Output struct {
	cv       [8]uint32
	block    [16]uint32
	counter  uint64
	blockLen uint32
	flags    uint32
}

func rotr(x uint32, n uint) uint32 { return x>>n | x<<(32-n) }
func g(s *[16]uint32, a, b, c, d int, mx, my uint32) {
	s[a] = s[a] + s[b] + mx
	s[d] = rotr(s[d]^s[a], 16)
	s[c] += s[d]
	s[b] = rotr(s[b]^s[c], 12)
	s[a] = s[a] + s[b] + my
	s[d] = rotr(s[d]^s[a], 8)
	s[c] += s[d]
	s[b] = rotr(s[b]^s[c], 7)
}
func compress(cv [8]uint32, m [16]uint32, counter uint64, n uint32, flags uint32) [16]uint32 {
	var s [16]uint32
	copy(s[:8], cv[:])
	copy(s[8:12], iv[:4])
	s[12] = uint32(counter)
	s[13] = uint32(counter >> 32)
	s[14] = n
	s[15] = flags
	sched := m
	for round := 0; round < 7; round++ {
		g(&s, 0, 4, 8, 12, sched[0], sched[1])
		g(&s, 1, 5, 9, 13, sched[2], sched[3])
		g(&s, 2, 6, 10, 14, sched[4], sched[5])
		g(&s, 3, 7, 11, 15, sched[6], sched[7])
		g(&s, 0, 5, 10, 15, sched[8], sched[9])
		g(&s, 1, 6, 11, 12, sched[10], sched[11])
		g(&s, 2, 7, 8, 13, sched[12], sched[13])
		g(&s, 3, 4, 9, 14, sched[14], sched[15])
		var next [16]uint32
		for i, p := range perm {
			next[i] = sched[p]
		}
		sched = next
	}
	for i := 0; i < 8; i++ {
		s[i] ^= s[i+8]
		s[i+8] ^= cv[i]
	}
	return s
}
func words(block []byte) [16]uint32 {
	var w [16]uint32
	var tmp [64]byte
	copy(tmp[:], block)
	for i := 0; i < 16; i++ {
		w[i] = binary.LittleEndian.Uint32(tmp[i*4:])
	}
	return w
}
func (o b3Output) chaining() [8]uint32 {
	x := compress(o.cv, o.block, o.counter, o.blockLen, o.flags)
	var out [8]uint32
	copy(out[:], x[:8])
	return out
}
func parentOutput(left, right [8]uint32) b3Output {
	var b [16]uint32
	copy(b[:8], left[:])
	copy(b[8:], right[:])
	return b3Output{iv, b, 0, 64, flagParent}
}
func chunkOutput(data []byte, counter uint64) b3Output {
	cv := iv
	blocks := (len(data) + 63) / 64
	if blocks == 0 {
		blocks = 1
	}
	for i := 0; i < blocks; i++ {
		start := i * 64
		end := start + 64
		if end > len(data) {
			end = len(data)
		}
		b := data[start:end]
		flags := uint32(0)
		if i == 0 {
			flags |= flagChunkStart
		}
		if i == blocks-1 {
			return b3Output{cv, words(b), counter, uint32(len(b)), flags | flagChunkEnd}
		}
		x := compress(cv, words(b), counter, 64, flags)
		copy(cv[:], x[:8])
	}
	panic("unreachable")
}
func blake3sum(data []byte) [32]byte {
	chunks := (len(data) + chunkLen - 1) / chunkLen
	if chunks == 0 {
		chunks = 1
	}
	var stack [][8]uint32
	for i := 0; i < chunks-1; i++ {
		out := chunkOutput(data[i*chunkLen:(i+1)*chunkLen], uint64(i))
		cv := out.chaining()
		total := i + 1
		for total&1 == 0 {
			left := stack[len(stack)-1]
			stack = stack[:len(stack)-1]
			cv = parentOutput(left, cv).chaining()
			total >>= 1
		}
		stack = append(stack, cv)
	}
	start := (chunks - 1) * chunkLen
	out := chunkOutput(data[start:], uint64(chunks-1))
	for i := len(stack) - 1; i >= 0; i-- {
		out = parentOutput(stack[i], out.chaining())
	}
	x := compress(out.cv, out.block, 0, out.blockLen, out.flags|flagRoot)
	var digest [32]byte
	for i := 0; i < 8; i++ {
		binary.LittleEndian.PutUint32(digest[i*4:], x[i])
	}
	return digest
}

// ---- independent canonical container / hash checker ----
type cursor struct {
	b []byte
	p int
}

func (c *cursor) take(n int) ([]byte, error) {
	if n < 0 || n > len(c.b)-c.p {
		return nil, errors.New("truncated")
	}
	out := c.b[c.p : c.p+n]
	c.p += n
	return out, nil
}
func (c *cursor) uleb() (uint64, error) {
	var v uint64
	var shift uint
	start := c.p
	for {
		// The tenth byte holds only bit 63: anything more does not fit in 64 bits.
		if c.p >= len(c.b) || shift >= 64 || (shift == 63 && c.b[c.p]&0x7f > 1) {
			return 0, errors.New("bad uleb")
		}
		q := c.b[c.p]
		c.p++
		v |= uint64(q&0x7f) << shift
		if q&0x80 == 0 {
			if c.p-start > 1 && q == 0 {
				return 0, errors.New("noncanonical uleb")
			}
			return v, nil
		}
		shift += 7
	}
}
func encULEB(v uint64) []byte {
	var out []byte
	for {
		b := byte(v & 0x7f)
		v >>= 7
		if v != 0 {
			b |= 0x80
		}
		out = append(out, b)
		if v == 0 {
			return out
		}
	}
}

type object struct {
	cid        [32]byte
	kind       uint64
	schema     uint64
	refs       [][32]byte
	body       []byte
	record     []byte
	offset     int
	payloadLen int
}
type store struct {
	raw      []byte
	root     [32]byte
	objects  []*object
	byCID    map[[32]byte]*object
	metadata [][]byte
}

func lessCID(a, b [32]byte) bool { return bytes.Compare(a[:], b[:]) < 0 }
func semanticCID(o *object) [32]byte {
	var x []byte
	x = append(x, []byte("XAX-SEM-1")...)
	x = append(x, encULEB(o.kind)...)
	x = append(x, encULEB(o.schema)...)
	x = append(x, encULEB(uint64(len(o.refs)))...)
	for _, r := range o.refs {
		x = append(x, r[:]...)
	}
	x = append(x, encULEB(uint64(len(o.body)))...)
	x = append(x, o.body...)
	return blake3sum(x)
}
func parseStore(data []byte) (*store, error) {
	c := cursor{b: data}
	magic, e := c.take(4)
	if e != nil || !bytes.Equal(magic, []byte{'X', 'A', 'X', 0}) {
		return nil, errors.New("bad magic")
	}
	maj, e := c.uleb()
	if e != nil || maj != 1 {
		return nil, errors.New("bad major")
	}
	_, e = c.uleb()
	if e != nil {
		return nil, e
	}
	suite, e := c.uleb()
	if e != nil || suite != 1 {
		return nil, errors.New("bad suite")
	}
	rb, e := c.take(32)
	if e != nil {
		return nil, e
	}
	var root [32]byte
	copy(root[:], rb)
	n, e := c.uleb()
	if e != nil {
		return nil, e
	}
	mn, e := c.uleb()
	if e != nil {
		return nil, e
	}
	flags, e := c.uleb()
	if e != nil || flags != 0 {
		return nil, errors.New("unsupported flags")
	}
	s := &store{raw: data, root: root, byCID: map[[32]byte]*object{}}
	var prev [32]byte
	havePrev := false
	for i := uint64(0); i < n; i++ {
		off := c.p
		plen, e := c.uleb()
		if e != nil {
			return nil, e
		}
		pfx := c.p - off
		payload, e := c.take(int(plen))
		if e != nil {
			return nil, e
		}
		pc := cursor{b: payload}
		cb, e := pc.take(32)
		if e != nil {
			return nil, e
		}
		var cid [32]byte
		copy(cid[:], cb)
		kind, e := pc.uleb()
		if e != nil {
			return nil, e
		}
		schema, e := pc.uleb()
		if e != nil || schema != 1 {
			return nil, errors.New("bad schema")
		}
		rn, e := pc.uleb()
		if e != nil {
			return nil, e
		}
		if rn > uint64(len(payload))/cidSize {
			return nil, errors.New("reference count past the record")
		}
		refs := make([][32]byte, rn)
		for j := range refs {
			b, e := pc.take(32)
			if e != nil {
				return nil, e
			}
			copy(refs[j][:], b)
			if j > 0 && !lessCID(refs[j-1], refs[j]) {
				return nil, errors.New("references not strict sorted")
			}
		}
		bl, e := pc.uleb()
		if e != nil {
			return nil, e
		}
		body, e := pc.take(int(bl))
		if e != nil || pc.p != len(pc.b) {
			return nil, errors.New("bad object length")
		}
		o := &object{cid: cid, kind: kind, schema: schema, refs: refs, body: append([]byte(nil), body...), record: append([]byte(nil), data[off:c.p]...), offset: off, payloadLen: int(plen)}
		if semanticCID(o) != cid {
			return nil, errors.New("object cid mismatch")
		}
		if havePrev && !lessCID(prev, cid) {
			return nil, errors.New("records not strict sorted")
		}
		prev = cid
		havePrev = true
		s.objects = append(s.objects, o)
		s.byCID[cid] = o
		_ = pfx
	}
	var prevMeta []byte
	for i := uint64(0); i < mn; i++ {
		off := c.p
		plen, e := c.uleb()
		if e != nil {
			return nil, e
		}
		_, e = c.take(int(plen))
		if e != nil {
			return nil, e
		}
		mc := cursor{b: data[c.p-int(plen) : c.p]}
		if _, e := mc.uleb(); e != nil { // tooling schema id, then the payload bytes
			return nil, e
		}
		if _, e := mc.lengthPrefixed(); e != nil || mc.p != len(mc.b) {
			return nil, errors.New("bad metadata record")
		}
		rec := append([]byte(nil), data[off:c.p]...)
		if prevMeta != nil && bytes.Compare(prevMeta, rec) >= 0 {
			return nil, errors.New("metadata not strict sorted")
		}
		prevMeta = rec
		s.metadata = append(s.metadata, rec)
	}
	il, e := c.uleb()
	if e != nil {
		return nil, e
	}
	idx, e := c.take(int(il))
	if e != nil {
		return nil, e
	}
	digestEnd := c.p
	stored, e := c.take(32)
	if e != nil {
		return nil, e
	}
	trail, e := c.take(4)
	if e != nil || !bytes.Equal(trail, []byte("XAXE")) || c.p != len(data) {
		return nil, errors.New("bad trailer")
	}
	d := blake3sum(data[:digestEnd])
	if !bytes.Equal(stored, d[:]) {
		return nil, errors.New("store digest mismatch")
	}
	ic := cursor{b: idx}
	for _, o := range s.objects {
		cb, e := ic.take(32)
		if e != nil || !bytes.Equal(cb, o.cid[:]) {
			return nil, errors.New("index cid mismatch")
		}
		off, e := ic.uleb()
		if e != nil || int(off) != o.offset {
			return nil, errors.New("index offset mismatch")
		}
		ln, e := ic.uleb()
		if e != nil || int(ln) != o.payloadLen {
			return nil, errors.New("index length mismatch")
		}
	}
	if ic.p != len(ic.b) {
		return nil, errors.New("index trailing bytes")
	}
	if s.byCID[s.root] == nil {
		return nil, errors.New("root missing")
	}
	for _, o := range s.objects {
		for _, r := range o.refs {
			if s.byCID[r] == nil {
				return nil, errors.New("reference missing")
			}
		}
	}
	seen := map[[32]byte]bool{}
	active := map[[32]byte]bool{}
	var walk func([32]byte) error
	walk = func(id [32]byte) error {
		if active[id] {
			return errors.New("cid cycle")
		}
		if seen[id] {
			return nil
		}
		active[id] = true
		for _, r := range s.byCID[id].refs {
			if e := walk(r); e != nil {
				return e
			}
		}
		delete(active, id)
		seen[id] = true
		return nil
	}
	if e := walk(s.root); e != nil {
		return nil, e
	}
	if len(seen) != len(s.objects) {
		return nil, errors.New("unreachable object")
	}
	return s, nil
}
func emitStore(s *store) []byte {
	var out []byte
	out = append(out, 'X', 'A', 'X', 0)
	out = append(out, encULEB(1)...)
	out = append(out, encULEB(0)...)
	out = append(out, encULEB(1)...)
	out = append(out, s.root[:]...)
	out = append(out, encULEB(uint64(len(s.objects)))...)
	out = append(out, encULEB(uint64(len(s.metadata)))...)
	out = append(out, 0)
	type ix struct {
		id      [32]byte
		off, ln int
	}
	var ids []ix
	for _, o := range s.objects {
		off := len(out)
		out = append(out, o.record...)
		ids = append(ids, ix{o.cid, off, o.payloadLen})
	}
	for _, m := range s.metadata {
		out = append(out, m...)
	}
	var idx []byte
	for _, x := range ids {
		idx = append(idx, x.id[:]...)
		idx = append(idx, encULEB(uint64(x.off))...)
		idx = append(idx, encULEB(uint64(x.ln))...)
	}
	out = append(out, encULEB(uint64(len(idx)))...)
	out = append(out, idx...)
	d := blake3sum(out)
	out = append(out, d[:]...)
	out = append(out, 'X', 'A', 'X', 'E')
	return out
}

// ---- exact semantic verifier for the bounded M11/M14 subset ----
type value struct{ tag, block, index, result uint64 }
type parsedBlock struct {
	params  [][32]byte
	nodes   []parsedNode
	term    uint64
	returns []value
	cond    *value
	edges   []edge
}
type parsedNode struct {
	op       uint64
	entity   *[32]byte
	operands []value
	results  [][32]byte
}
type edge struct {
	target uint64
	args   []value
}
type parsedGraph struct {
	entry  uint64
	blocks []parsedBlock
}

func refAt(o *object, i uint64) ([32]byte, error) {
	if i >= uint64(len(o.refs)) {
		return [32]byte{}, errors.New("reference index out of range")
	}
	return o.refs[i], nil
}
func readValue(c *cursor) (value, error) {
	t, e := c.uleb()
	if e != nil || t > 1 {
		return value{}, errors.New("bad value tag")
	}
	b, e := c.uleb()
	if e != nil {
		return value{}, e
	}
	i, e := c.uleb()
	if e != nil {
		return value{}, e
	}
	v := value{tag: t, block: b, index: i}
	if t == 1 {
		r, e := c.uleb()
		if e != nil {
			return value{}, e
		}
		v.result = r
	}
	return v, nil
}
func parseGraph(o *object) (parsedGraph, error) {
	c := cursor{b: o.body}
	bc, e := c.uleb()
	if e != nil || bc == 0 || bc > uint64(len(o.body)) {
		return parsedGraph{}, errors.New("bad block count")
	}
	entry, e := c.uleb()
	if e != nil || entry >= bc {
		return parsedGraph{}, errors.New("bad entry")
	}
	g := parsedGraph{entry: entry, blocks: make([]parsedBlock, bc)}
	used := map[[32]byte]bool{}
	for bi := range g.blocks {
		pc, e := c.uleb()
		if e != nil {
			return g, e
		}
		for j := uint64(0); j < pc; j++ {
			ri, e := c.uleb()
			if e != nil {
				return g, e
			}
			r, e := refAt(o, ri)
			if e != nil {
				return g, e
			}
			g.blocks[bi].params = append(g.blocks[bi].params, r)
			used[r] = true
		}
		nc, e := c.uleb()
		if e != nil {
			return g, e
		}
		for j := uint64(0); j < nc; j++ {
			op, e := c.uleb()
			if e != nil {
				return g, e
			}
			if op != 1 && op != 3 && op != 5 && op != 6 && op != 35 && op != 36 && op != 37 {
				return g, fmt.Errorf("unsupported op %d", op)
			}
			n := parsedNode{op: op}
			if op == 5 || op == 6 {
				ri, e := c.uleb()
				if e != nil {
					return g, e
				}
				r, e := refAt(o, ri)
				if e != nil {
					return g, e
				}
				n.entity = &r
				used[r] = true
			}
			oc, e := c.uleb()
			if e != nil {
				return g, e
			}
			for k := uint64(0); k < oc; k++ {
				v, e := readValue(&c)
				if e != nil {
					return g, e
				}
				n.operands = append(n.operands, v)
			}
			rc, e := c.uleb()
			if e != nil {
				return g, e
			}
			for k := uint64(0); k < rc; k++ {
				ri, e := c.uleb()
				if e != nil {
					return g, e
				}
				r, e := refAt(o, ri)
				if e != nil {
					return g, e
				}
				n.results = append(n.results, r)
				used[r] = true
			}
			if op >= 35 && op <= 37 {
				ac, e := c.uleb()
				if e != nil || ac != 0 {
					return g, errors.New("meta attributes unsupported")
				}
			}
			g.blocks[bi].nodes = append(g.blocks[bi].nodes, n)
		}
		term, e := c.uleb()
		if e != nil {
			return g, e
		}
		g.blocks[bi].term = term
		switch term {
		case 2:
			v, e := readValue(&c)
			if e != nil {
				return g, e
			}
			g.blocks[bi].cond = &v
			for x := 0; x < 2; x++ {
				t, e := c.uleb()
				if e != nil {
					return g, e
				}
				ac, e := c.uleb()
				if e != nil {
					return g, e
				}
				ed := edge{target: t}
				for k := uint64(0); k < ac; k++ {
					v, e := readValue(&c)
					if e != nil {
						return g, e
					}
					ed.args = append(ed.args, v)
				}
				g.blocks[bi].edges = append(g.blocks[bi].edges, ed)
			}
		case 3:
			rc, e := c.uleb()
			if e != nil {
				return g, e
			}
			for k := uint64(0); k < rc; k++ {
				v, e := readValue(&c)
				if e != nil {
					return g, e
				}
				g.blocks[bi].returns = append(g.blocks[bi].returns, v)
			}
		default:
			return g, fmt.Errorf("unsupported terminator %d", term)
		}
	}
	if c.p != len(c.b) {
		return g, errors.New("graph trailing bytes")
	}
	if len(used) != len(o.refs) {
		return g, errors.New("unused graph reference")
	}
	return g, nil
}
func verifyType(o *object) error {
	if o.kind != 4 {
		return errors.New("expected type")
	}
	c := cursor{b: o.body}
	form, e := c.uleb()
	if e != nil {
		return e
	}
	switch form {
	case 1:
		w, e := c.uleb()
		if e != nil || w < 1 || len(o.refs) != 0 {
			return errors.New("bad bits type")
		}
	case 5:
		k, e := c.uleb()
		if e != nil || (k != 3 && k != 6 && k != 7) || len(o.refs) != 0 {
			return errors.New("bad opaque type")
		}
	case 7:
		f, e := c.uleb()
		if e != nil || (f != 1 && f != 2) || len(o.refs) != 0 {
			return errors.New("bad float type")
		}
	case 11:
		if len(o.refs) != 0 {
			return errors.New("bad link type")
		}
	default:
		return fmt.Errorf("unsupported type form %d", form)
	}
	if c.p != len(c.b) {
		return errors.New("type trailing bytes")
	}
	return nil
}
func refList(o *object, allowed map[uint64]bool, s *store) error {
	c := cursor{b: o.body}
	n, e := c.uleb()
	if e != nil || n != uint64(len(o.refs)) {
		return errors.New("bad reference list")
	}
	for i := uint64(0); i < n; i++ {
		x, e := c.uleb()
		if e != nil || x != i {
			return errors.New("noncanonical reference-list index")
		}
		if !allowed[s.byCID[o.refs[x]].kind] {
			return errors.New("reference kind mismatch")
		}
	}
	if c.p != len(c.b) {
		return errors.New("reference-list trailing")
	}
	return nil
}

// lengthPrefixed reads a `bytes` field: length || raw bytes (XAX_PROTOTYPE_SCHEMA_V1 section 1).
func (c *cursor) lengthPrefixed() ([]byte, error) {
	n, e := c.uleb()
	if e != nil {
		return nil, e
	}
	if n > uint64(len(c.b)-c.p) {
		return nil, errors.New("byte field past the body")
	}
	return c.take(int(n))
}

// listCount reads a list's element count; every element takes at least one byte.
func (c *cursor) listCount() (uint64, error) {
	n, e := c.uleb()
	if e != nil {
		return 0, e
	}
	if n > uint64(len(c.b)-c.p) {
		return 0, errors.New("list count past the body")
	}
	return n, nil
}

// verifyConstant checks a kind-5 object (XAX_PROTOTYPE_SCHEMA_V1 kind 5; XAX_SPEC 4.6 and, for links, 5.6): a type
// reference and the value's exact bytes. It returns the type.
func verifyConstant(o *object, s *store) ([32]byte, error) {
	var z [32]byte
	c := cursor{b: o.body}
	i, e := c.uleb()
	if e != nil {
		return z, e
	}
	if i != 0 || len(o.refs) != 1 {
		return z, errors.New("constant must reference exactly its type")
	}
	t := s.byCID[o.refs[0]]
	if e := verifyType(t); e != nil {
		return z, fmt.Errorf("constant type: %w", e)
	}
	v, e := c.lengthPrefixed()
	if e != nil {
		return z, fmt.Errorf("constant value: %w", e)
	}
	if c.p != len(c.b) {
		return z, errors.New("constant trailing bytes")
	}
	tc := cursor{b: t.body}
	form, e := tc.uleb()
	if e != nil {
		return z, e
	}
	switch form {
	case 1:
		w, e := tc.uleb()
		if e != nil {
			return z, e
		}
		n := w / 8
		if w%8 != 0 {
			n++
		}
		if uint64(len(v)) != n {
			return z, errors.New("bits constant: value is not ceil(N/8) bytes")
		}
		if w%8 != 0 && v[len(v)-1]>>(w%8) != 0 {
			return z, errors.New("bits constant: unused high bits are set")
		}
	case 7:
		f, e := tc.uleb()
		if e != nil {
			return z, e
		}
		if f == 1 {
			if len(v) != 4 {
				return z, errors.New("binary32 constant: value is not 4 bytes")
			}
			x := binary.LittleEndian.Uint32(v)
			if x&0x7f800000 == 0x7f800000 && x&0x007fffff != 0 && x != 0x7fc00000 {
				return z, errors.New("binary32 constant: NaN other than the canonical quiet NaN")
			}
		} else {
			if len(v) != 8 {
				return z, errors.New("binary64 constant: value is not 8 bytes")
			}
			x := binary.LittleEndian.Uint64(v)
			if x&0x7ff0000000000000 == 0x7ff0000000000000 && x&0x000fffffffffffff != 0 && x != 0x7ff8000000000000 {
				return z, errors.New("binary64 constant: NaN other than the canonical quiet NaN")
			}
		}
	case 11:
		if len(v) != 8 || binary.LittleEndian.Uint64(v) != 0 {
			return z, errors.New("link constant: only null (8 zero bytes) exists")
		}
	default:
		return z, fmt.Errorf("constant of type form %d: only bits, float and link types have constants", form)
	}
	return o.refs[0], nil
}

// name reads a `bytes` field that must not be empty.
func (c *cursor) name(what string) ([]byte, error) {
	b, e := c.lengthPrefixed()
	if e == nil && len(b) == 0 {
		e = fmt.Errorf("empty %s", what)
	}
	return b, e
}

// verifyPackage checks a kind-9 object (XAX_PROTOTYPE_SCHEMA_V1 kind 9). The identity and every name are non-empty and
// there is at least one module, as `xaxc verify` requires. Build entry, feature and configuration names
// are the schema's named schemas, sorted by name. Where the schema requires a sorted list without saying by what key
// (dependencies, capabilities), a list of two or more is rejected as not checkable.
func verifyPackage(o *object, s *store) error {
	c := cursor{b: o.body}
	used := map[[32]byte]bool{}
	ref := func(kind uint64, what string) ([32]byte, error) {
		var z [32]byte
		i, e := c.uleb()
		if e != nil {
			return z, e
		}
		r, e := refAt(o, i)
		if e != nil {
			return z, e
		}
		if s.byCID[r].kind != kind {
			return z, fmt.Errorf("package %s references kind %d, not %d", what, s.byCID[r].kind, kind)
		}
		used[r] = true
		return r, nil
	}
	if _, e := c.name("package logical identity"); e != nil {
		return e
	}
	n, e := c.listCount()
	if e != nil {
		return e
	}
	if n == 0 {
		return errors.New("package without modules")
	}
	var last [32]byte
	for i := uint64(0); i < n; i++ {
		r, e := ref(2, "module")
		if e != nil {
			return e
		}
		if i > 0 && !lessCID(last, r) {
			return errors.New("package modules not strictly sorted")
		}
		last = r
	}
	n, e = c.listCount()
	if e != nil {
		return e
	}
	if n > 1 {
		return errors.New("unsupported: two or more dependencies (the schema gives no sort key)")
	}
	for i := uint64(0); i < n; i++ {
		tag, e := c.uleb()
		if e != nil {
			return e
		}
		switch tag {
		case 1:
			if _, e := ref(9, "dependency"); e != nil {
				return e
			}
		case 2:
			if _, e := c.name("dependency identity"); e != nil {
				return e
			}
		default:
			return fmt.Errorf("package dependency tag %d", tag)
		}
	}
	n, e = c.listCount()
	if e != nil {
		return e
	}
	var previous []byte
	for i := uint64(0); i < n; i++ {
		name, e := c.name("build entry name")
		if e != nil {
			return e
		}
		if i > 0 && bytes.Compare(previous, name) >= 0 {
			return errors.New("package build entry names not strictly sorted")
		}
		previous = name
		if _, e := ref(3, "build entry"); e != nil {
			return e
		}
	}
	for _, what := range []string{"feature", "configuration"} {
		n, e = c.listCount()
		if e != nil {
			return e
		}
		previous = nil
		for i := uint64(0); i < n; i++ {
			name, e := c.name(what + " name")
			if e != nil {
				return e
			}
			if i > 0 && bytes.Compare(previous, name) >= 0 {
				return fmt.Errorf("package %s names not strictly sorted", what)
			}
			previous = name
			t, e := ref(4, what)
			if e != nil {
				return e
			}
			if e := verifyType(s.byCID[t]); e != nil {
				return fmt.Errorf("package %s type: %w", what, e)
			}
		}
	}
	n, e = c.listCount()
	if e != nil {
		return e
	}
	if n > 1 {
		return errors.New("unsupported: two or more capabilities (the schema gives no sort key)")
	}
	for i := uint64(0); i < n; i++ {
		kind, e := c.uleb()
		if e != nil {
			return e
		}
		if kind < 1 || kind > 9 {
			return fmt.Errorf("package capability kind %d", kind)
		}
		if _, e := c.lengthPrefixed(); e != nil {
			return e
		}
	}
	if c.p != len(c.b) {
		return errors.New("package trailing bytes")
	}
	if len(used) != len(o.refs) {
		return errors.New("unused package reference")
	}
	return nil
}

func functionParts(o *object) ([32]byte, [][32]byte, [][32]byte, error) {
	var z [32]byte
	c := cursor{b: o.body}
	used := map[[32]byte]bool{}
	gi, e := c.uleb()
	if e != nil {
		return z, nil, nil, e
	}
	g, e := refAt(o, gi)
	if e != nil {
		return z, nil, nil, e
	}
	used[g] = true
	pn, e := c.uleb()
	if e != nil {
		return z, nil, nil, e
	}
	var ps [][32]byte
	for i := uint64(0); i < pn; i++ {
		ri, e := c.uleb()
		if e != nil {
			return z, nil, nil, e
		}
		r, e := refAt(o, ri)
		if e != nil {
			return z, nil, nil, e
		}
		ps = append(ps, r)
		used[r] = true
	}
	rn, e := c.uleb()
	if e != nil {
		return z, nil, nil, e
	}
	var rs [][32]byte
	for i := uint64(0); i < rn; i++ {
		ri, e := c.uleb()
		if e != nil {
			return z, nil, nil, e
		}
		r, e := refAt(o, ri)
		if e != nil {
			return z, nil, nil, e
		}
		rs = append(rs, r)
		used[r] = true
	}
	if c.p != len(c.b) {
		return z, nil, nil, errors.New("function trailing")
	}
	if len(used) != len(o.refs) {
		return z, nil, nil, errors.New("unused function reference")
	}
	return g, ps, rs, nil
}
func typeOf(v value, g parsedGraph) ([32]byte, error) {
	var z [32]byte
	if v.block >= uint64(len(g.blocks)) {
		return z, errors.New("value block")
	}
	b := g.blocks[v.block]
	if v.tag == 0 {
		if v.index >= uint64(len(b.params)) {
			return z, errors.New("parameter index")
		}
		return b.params[v.index], nil
	}
	if v.index >= uint64(len(b.nodes)) {
		return z, errors.New("node index")
	}
	n := b.nodes[v.index]
	if v.result >= uint64(len(n.results)) {
		return z, errors.New("result index")
	}
	return n.results[v.result], nil
}

// dominators: d[b][a] is true when block a dominates block b (XAX_SPEC 3.4), as the greatest solution of: the entry is
// dominated by itself; any other block by itself and by what dominates every one of its predecessors; a non-entry block
// without predecessors by itself only. The specification does not say what dominates an unreachable block; this is what
// `xaxc verify` does (ADR-502). It follows that an unreachable predecessor-less block that branches into a reachable one
// takes the other blocks' dominance away from it, and that a cycle of unreachable blocks is dominated by every block.
func dominators(g parsedGraph) ([][]bool, error) {
	n := len(g.blocks)
	if n > 4096 {
		return nil, errors.New("unsupported: more than 4096 blocks")
	}
	preds := make([][]int, n)
	for bi, b := range g.blocks {
		for _, ed := range b.edges {
			if ed.target >= uint64(n) {
				return nil, errors.New("edge target")
			}
			preds[ed.target] = append(preds[ed.target], bi)
		}
	}
	d := make([][]bool, n)
	for i := range d {
		d[i] = make([]bool, n)
		for j := range d[i] {
			d[i][j] = uint64(i) != g.entry || j == i
		}
	}
	for changed := true; changed; {
		changed = false
		for i := range d {
			if uint64(i) == g.entry {
				continue
			}
			for j := range d[i] {
				v := i == j
				if !v && len(preds[i]) != 0 {
					v = true
					for _, p := range preds[i] {
						v = v && d[p][j]
					}
				}
				if v != d[i][j] {
					d[i][j] = v
					changed = true
				}
			}
		}
	}
	return d, nil
}

// available: v names a parameter or node result that dominates its use in block bi before node ni (ni is the block's
// node count for the terminator).
func available(v value, bi, ni int, g parsedGraph, d [][]bool) error {
	if _, e := typeOf(v, g); e != nil {
		return e
	}
	if v.block == uint64(bi) {
		if v.tag == 1 && v.index >= uint64(ni) {
			return errors.New("dominance")
		}
		return nil
	}
	if !d[bi][v.block] {
		return errors.New("dominance")
	}
	return nil
}

func verifyGraph(o *object, s *store) error {
	g, e := parseGraph(o)
	if e != nil {
		return e
	}
	d, e := dominators(g)
	if e != nil {
		return e
	}
	for bi, b := range g.blocks {
		for _, t := range b.params {
			if e := verifyType(s.byCID[t]); e != nil {
				return e
			}
		}
		for ni, n := range b.nodes {
			for _, v := range n.operands {
				if e := available(v, bi, ni, g, d); e != nil {
					return e
				}
			}
			for _, t := range n.results {
				if e := verifyType(s.byCID[t]); e != nil {
					return e
				}
			}
			switch n.op {
			case 1, 3:
				if len(n.operands) != 2 || len(n.results) != 1 {
					return errors.New("arithmetic arity")
				}
				a, _ := typeOf(n.operands[0], g)
				b2, _ := typeOf(n.operands[1], g)
				if a != b2 || a != n.results[0] || !isForm(s.byCID[a], 1) {
					return errors.New("arithmetic type")
				}
			case 6:
				if n.entity == nil || s.byCID[*n.entity].kind != 5 {
					return errors.New("constant entity")
				}
				t, e := verifyConstant(s.byCID[*n.entity], s)
				if e != nil {
					return e
				}
				if len(n.operands) != 0 || len(n.results) != 1 || n.results[0] != t {
					return errors.New("constant node: no operand and one result of the constant's type")
				}
			case 5:
				if n.entity == nil || s.byCID[*n.entity].kind != 3 {
					return errors.New("call entity")
				}
				_, ps, rs, e := functionParts(s.byCID[*n.entity])
				if e != nil {
					return e
				}
				if len(ps) != len(n.operands) || len(rs) != len(n.results) {
					return errors.New("call arity")
				}
				for i, v := range n.operands {
					t, _ := typeOf(v, g)
					if t != ps[i] {
						return errors.New("call input type")
					}
				}
				for i, t := range n.results {
					if t != rs[i] {
						return errors.New("call output type")
					}
				}
			case 35, 36, 37:
				if len(n.operands) != 1 || len(n.results) != 1 {
					return errors.New("meta arity")
				}
				in, _ := typeOf(n.operands[0], g)
				if n.op == 35 || n.op == 36 {
					if !isOpaque(s.byCID[in], 6) {
						return errors.New("meta object input")
					}
				} else if !isOpaque(s.byCID[in], 3) {
					return errors.New("materialize function input")
				}
				if n.op == 35 && !isOpaque(s.byCID[n.results[0]], 7) {
					return errors.New("canonical store result")
				}
				if n.op == 36 && !isBits(s.byCID[n.results[0]], 1) {
					return errors.New("verify result")
				}
				if n.op == 37 && !isOpaque(s.byCID[n.results[0]], 6) {
					return errors.New("materialize result")
				}
			}
		}
		if b.term == 3 {
			for _, v := range b.returns {
				if e := available(v, bi, len(b.nodes), g, d); e != nil {
					return e
				}
			}
		}
		if b.term == 2 {
			if e := available(*b.cond, bi, len(b.nodes), g, d); e != nil {
				return e
			}
			ct, e := typeOf(*b.cond, g)
			if e != nil || !isBits(s.byCID[ct], 1) {
				return errors.New("condition type")
			}
			for _, ed := range b.edges {
				if ed.target >= uint64(len(g.blocks)) || len(ed.args) != len(g.blocks[ed.target].params) {
					return errors.New("edge arity")
				}
				for i, v := range ed.args {
					if e := available(v, bi, len(b.nodes), g, d); e != nil {
						return e
					}
					t, _ := typeOf(v, g)
					if t != g.blocks[ed.target].params[i] {
						return errors.New("edge type")
					}
				}
			}
		}
	}
	return nil
}
func isForm(o *object, f uint64) bool {
	if o == nil || o.kind != 4 {
		return false
	}
	c := cursor{b: o.body}
	x, e := c.uleb()
	return e == nil && x == f
}
func isBits(o *object, w uint64) bool {
	if o == nil || o.kind != 4 {
		return false
	}
	c := cursor{b: o.body}
	f, e := c.uleb()
	if e != nil || f != 1 {
		return false
	}
	x, e := c.uleb()
	return e == nil && x == w && c.p == len(c.b)
}
func isOpaque(o *object, k uint64) bool {
	if o == nil || o.kind != 4 {
		return false
	}
	c := cursor{b: o.body}
	f, e := c.uleb()
	if e != nil || f != 5 {
		return false
	}
	x, e := c.uleb()
	return e == nil && x == k && c.p == len(c.b)
}
func verifySemantics(s *store) error {
	for _, o := range s.objects {
		switch o.kind {
		case 1:
			if e := refList(o, map[uint64]bool{2: true}, s); e != nil {
				return e
			}
		case 2:
			// Every member kind the schema lists; a kind semantic mode does not check is rejected at that object.
			if e := refList(o, map[uint64]bool{3: true, 4: true, 5: true, 6: true, 8: true, 11: true}, s); e != nil {
				return e
			}
		case 3:
			g, ps, rs, e := functionParts(o)
			if e != nil {
				return e
			}
			if s.byCID[g] == nil || s.byCID[g].kind != 7 {
				return errors.New("function graph")
			}
			for _, t := range append(ps, rs...) {
				if e := verifyType(s.byCID[t]); e != nil {
					return e
				}
			}
			pg, e := parseGraph(s.byCID[g])
			if e != nil {
				return e
			}
			if pg.blocks[pg.entry].params == nil && len(ps) != 0 {
				return errors.New("function parameters")
			}
			if len(pg.blocks[pg.entry].params) != len(ps) {
				return errors.New("function parameter count")
			}
			for i, t := range ps {
				if pg.blocks[pg.entry].params[i] != t {
					return errors.New("function parameter type")
				}
			}
			for _, b := range pg.blocks {
				if b.term == 3 {
					if len(b.returns) != len(rs) {
						return errors.New("return arity")
					}
					for i, v := range b.returns {
						t, e := typeOf(v, pg)
						if e != nil || t != rs[i] {
							return errors.New("return type")
						}
					}
				}
			}
		case 4:
			if e := verifyType(o); e != nil {
				return e
			}
		case 5:
			if _, e := verifyConstant(o, s); e != nil {
				return e
			}
		case 7:
			if e := verifyGraph(o, s); e != nil {
				return e
			}
		case 9:
			if e := verifyPackage(o, s); e != nil {
				return e
			}
		default:
			return fmt.Errorf("unsupported object kind %d", o.kind)
		}
	}
	return nil
}

// Read mode (ADR-555): every object of all eleven kinds is decoded to the last byte, as XAX_PROTOTYPE_SCHEMA_V1 and
// XAX_SPEC lay it out. Each reference must resolve, be used and name an allowed kind; lists with a stated order are in
// it. No typing, linearity, effect, memory or target rule is checked: this is not verification.

type reader struct {
	cursor
	o    *object
	s    *store
	used map[uint64]bool
	err  error
}

func (r *reader) fail(format string, a ...any) {
	if r.err == nil {
		r.err = fmt.Errorf(format, a...)
	}
}
func (r *reader) n() uint64 {
	if r.err != nil {
		return 0
	}
	v, e := r.uleb()
	if e != nil {
		r.fail("%v", e)
	}
	return v
}

// count is a list length; every element takes at least one byte, so it also bounds every loop below.
func (r *reader) count() uint64 {
	n := r.n()
	if n > uint64(len(r.b)-r.p) {
		r.fail("list count past the body")
		return 0
	}
	return n
}
func (r *reader) each(f func()) uint64 {
	n := r.count()
	for i := uint64(0); i < n && r.err == nil; i++ {
		f()
	}
	return n
}
func (r *reader) raw(n uint64) []byte {
	if r.err != nil {
		return nil
	}
	if n > uint64(len(r.b)-r.p) {
		r.fail("truncated")
		return nil
	}
	out, _ := r.take(int(n))
	return out
}
func (r *reader) bytes() []byte { return r.raw(r.n()) }
func (r *reader) name() []byte {
	b := r.bytes()
	if len(b) == 0 {
		r.fail("empty name or identity")
	}
	return b
}
func (r *reader) boolean() {
	if b := r.raw(1); len(b) == 1 && b[0] > 1 {
		r.fail("boolean is not 0 or 1")
	}
}
func (r *reader) within(lo, hi uint64, what string) uint64 {
	v := r.n()
	if v < lo || v > hi {
		r.fail("%s %d is not %d..%d", what, v, lo, hi)
	}
	return v
}

// ref reads a reference index; no kind given means any kind.
func (r *reader) ref(kinds ...uint64) *object {
	i := r.n()
	if r.err != nil {
		return &object{}
	}
	if i >= uint64(len(r.o.refs)) {
		r.fail("reference index out of range")
		return &object{}
	}
	r.used[i] = true
	t := r.s.byCID[r.o.refs[i]]
	ok := len(kinds) == 0
	for _, k := range kinds {
		ok = ok || t.kind == k
	}
	if !ok {
		r.fail("reference of kind %d where %v is required", t.kind, kinds)
	}
	return t
}

// build reads a reference to a build object; its leading tag, the form, is one of forms.
func (r *reader) build(forms ...uint64) {
	t := r.ref(10)
	ok := false
	for _, form := range forms {
		ok = ok || len(t.body) > 0 && uint64(t.body[0]) == form
	}
	if r.err == nil && !ok {
		r.fail("reference is not build form %v", forms)
	}
}
func (r *reader) ascending(previous *[]byte, key []byte) {
	if *previous != nil && bytes.Compare(*previous, key) >= 0 {
		r.fail("list is not strictly sorted")
	}
	*previous = append([]byte{}, key...)
}
func (r *reader) capability() []byte {
	k := r.within(1, 9, "capability kind")
	return append([]byte{byte(k)}, r.bytes()...)
}

func (r *reader) typeBody() {
	switch form := r.n(); form {
	case 1: // bits
		r.within(1, ^uint64(0), "bit width")
	case 2: // pointer
		r.within(1, ^uint64(0), "address space")
		r.ref(4)
		r.within(1, 3, "permission")
		if a := r.n(); a == 0 || a&(a-1) != 0 {
			r.fail("alignment is not a power of two")
		}
	case 3: // effect: an omitted instance is zero
		r.within(1, 11, "effect domain")
		if r.p < len(r.b) {
			r.within(1, ^uint64(0), "effect instance")
		}
	case 4: // resource: two fields is the stack owner, kind 1 in state 1
		kind := r.within(1, ^uint64(0), "resource kind")
		state := r.within(1, ^uint64(0), "resource state")
		if r.p == len(r.b) && (kind != 1 || state != 1) {
			r.fail("short resource form")
		}
		if r.p < len(r.b) {
			// affine, partitionable, releasable, acquirable; or contract-owned alone (ADR-503)
			if flags := r.n(); flags > 16 {
				r.fail("resource flags %d", flags)
			}
			r.n()
			last := uint64(0)
			r.each(func() {
				t := r.n()
				if t <= last || t == state {
					r.fail("resource transitions")
				}
				last = t
			})
		}
	case 5:
		r.within(1, 7, "opaque kind")
	case 6:
		r.name()
	case 7:
		r.within(1, 2, "float format")
	case 8: // tuple
		r.each(func() { r.ref(4) })
	case 9: // array
		r.ref(4)
		r.n()
	case 10: // sum
		if r.each(func() { r.ref(4) }) == 0 {
			r.fail("sum without variants")
		}
	case 11: // link
	case 12: // secret bits: the width, and the bits type of that width
		width := r.within(1, ^uint64(0), "bit width")
		// the one reference has no index in the body
		if len(r.o.refs) == 1 {
			r.used[0] = true
		}
		if r.err == nil && (len(r.o.refs) != 1 || r.s.byCID[r.o.refs[0]].kind != 4 ||
			!bytes.Equal(r.s.byCID[r.o.refs[0]].body, binary.AppendUvarint([]byte{1}, width))) {
			r.fail("secret type does not wrap the bits type of its width")
		}
	default:
		r.fail("type form %d", form)
	}
}

// targetBody: identity, then nothing (a declaration carrier) or a native profile.
func (r *reader) targetBody() {
	number := func() { r.n() }
	r.name()
	if r.err != nil || r.p == len(r.b) {
		return
	}
	profile := r.within(1, 5, "target profile")
	architecture := r.within(1, 7, "architecture")
	for i := 0; i < 4; i++ { // abi, image format, word and pointer bits
		r.n()
	}
	if architecture == 1 || architecture == 3 {
		r.n() // stack alignment
		r.n() // shadow space
		r.each(number)
		r.n() // result register
		r.each(number)
	}
	r.each(number) // operations
	r.each(number) // terminators
	if profile == 2 || profile == 5 {
		r.each(number) // atomic widths
		r.each(number) // scopes
		r.each(number) // families
		r.each(func() {
			for i := 0; i < 7; i++ {
				r.n()
			}
			r.each(number) // effect domains
			r.n()
			r.n()
		})
	}
	if profile == 3 {
		r.n() // lane width
		r.n() // maximum groups
		r.each(number)
		r.each(func() { // memory space
			for i := 0; i < 4; i++ {
				r.n()
			}
			r.each(number)
			r.each(number)
			r.boolean()
			r.boolean()
		})
	}
	if profile >= 3 { // target operation contracts
		r.each(func() {
			r.n()
			r.n()
			r.n()
			for side := 0; side < 2; side++ {
				r.each(func() { r.n(); r.n(); r.n() })
			}
			r.each(number)
			r.n()
			r.n()
			r.boolean()
			r.boolean()
			r.bytes()
		})
	}
}

var entityKinds = map[uint64]uint64{5: 3, 6: 5, 30: 6, 41: 3, 42: 6, 43: 11}

func hasAttributes(op uint64) bool {
	return op >= 7 && op <= 11 || op >= 20 && op <= 40 || op == 48 || op == 52 || op == 53 || op >= 55 && op <= 57 ||
		op == 61 || op >= 63 && op <= 66 || op >= 73 && op <= 78
}

func (r *reader) graphBody() {
	blocks := r.count()
	if blocks == 0 || r.n() >= blocks {
		r.fail("block count or entry")
		return
	}
	params := make([]uint64, blocks)
	results := make([][]uint64, blocks)
	var values []value
	operand := func() {
		if r.err != nil {
			return
		}
		v, e := readValue(&r.cursor)
		if e != nil {
			r.fail("%v", e)
		}
		values = append(values, v)
	}
	edge := func() {
		if r.n() >= blocks {
			r.fail("edge target")
		}
		r.each(operand)
	}
	for b := uint64(0); b < blocks && r.err == nil; b++ {
		params[b] = r.each(func() { r.ref(4) })
		r.each(func() {
			op := r.within(1, 95, "operation")
			if op == 4 {
				r.n() // group member
			}
			if kind, ok := entityKinds[op]; ok {
				r.ref(kind)
			}
			r.each(operand)
			results[b] = append(results[b], r.each(func() { r.ref(4) }))
			if hasAttributes(op) {
				r.each(func() { r.n() })
			}
		})
		switch r.within(1, 4, "terminator") {
		case 1:
			edge()
		case 2:
			operand()
			edge()
			edge()
		case 3:
			r.each(operand)
		case 4: // empty, or a 16-bit reason and target bytes
			if payload := r.bytes(); len(payload) != 0 {
				c := cursor{b: payload}
				if reason, e := c.uleb(); e != nil || reason > 0xffff {
					r.fail("trap payload")
				}
			}
		}
	}
	for _, v := range values {
		if r.err != nil {
			return
		}
		ok := v.block < blocks
		if ok && v.tag == 0 {
			ok = v.index < params[v.block]
		} else if ok {
			ok = v.index < uint64(len(results[v.block])) && v.result < results[v.block][v.index]
		}
		if !ok {
			r.fail("value names no parameter or result")
		}
	}
}

func (r *reader) packageBody() {
	r.name()
	var last []byte
	if r.each(func() { t := r.ref(2); r.ascending(&last, t.cid[:]) }) == 0 {
		r.fail("package without modules")
	}
	last = nil
	r.each(func() {
		var key []byte
		switch r.n() {
		case 1:
			t := r.ref(9)
			key = append([]byte{1}, t.cid[:]...)
		case 2: // the key is the tag and the length-prefixed identity
			start := r.p
			r.name()
			key = append([]byte{2}, r.b[start:r.p]...)
		default:
			r.fail("dependency tag")
		}
		r.ascending(&last, key)
	})
	for _, kind := range []uint64{3, 4, 4} { // build entries, features, configurations
		last = nil
		r.each(func() {
			r.ascending(&last, r.name())
			r.ref(kind)
		})
	}
	last = nil
	r.each(func() { r.ascending(&last, r.capability()) })
}

func (r *reader) buildBody() {
	var last []byte
	strings := func() {
		last = nil
		r.each(func() { r.ascending(&last, r.name()) })
	}
	// the fields a profile (form 1) and a contract profile (form 9) share
	profile := func() {
		r.within(1, 3, "build mode")
		r.n()
		r.n()
		var identity, granted []byte
		r.each(func() { // sorted by identity, then capability
			i, c := r.name(), r.capability()
			if order := bytes.Compare(identity, i); identity != nil && (order > 0 || order == 0 && bytes.Compare(granted, c) >= 0) {
				r.fail("list is not strictly sorted")
			}
			identity, granted = i, c
		})
	}
	switch form := r.n(); form {
	case 1: // profile
		profile()
	case 2: // request
		r.ref(9)
		r.bytes()
		r.ref(6)
		r.build(1, 9)
		for i := 0; i < 2; i++ { // features, configurations
			last = nil
			r.each(func() {
				r.ascending(&last, r.bytes())
				r.ref(5)
			})
		}
		last = nil
		if r.each(func() { r.ascending(&last, []byte{byte(r.within(1, 7, "artifact kind"))}) }) == 0 {
			r.fail("request without artifacts")
		}
	case 3: // snapshot
		r.build(2)
		r.name()
		r.build(4)
		last = nil
		r.each(func() { t := r.ref(9); r.ascending(&last, t.cid[:]) })
		last = nil
		r.each(func() { t := r.ref(10); r.ascending(&last, t.cid[:]) })
		last = nil
		r.each(func() { r.ascending(&last, r.raw(cidSize)) })
	case 4: // trust policy
		r.boolean()
		r.boolean()
		strings()
		strings()
	case 5: // provenance
		r.build(3)
		r.build(2)
		r.ref(6)
		r.build(1, 9)
		r.raw(3 * cidSize)
		r.bytes()
	case 6: // signature
		r.ref()
		r.name()
		r.name()
		r.name()
	case 7: // optimization policy
		for i := 0; i < 9; i++ {
			r.n()
		}
		r.boolean()
	case 8: // behavioural obligation (ADR-554): subject, precondition, postcondition, parameter ranges, scope
		r.ref(3)
		var pre, post uint64
		for i := 0; i < 2; i++ {
			pre, post = post, r.within(0, 1, "predicate count")
			if post == 1 {
				r.ref(3)
			}
		}
		next, at, points := uint64(0), uint64(0), true
		ranges := r.each(func() {
			param := r.within(next, 65535, "range parameter")
			next = param + 1
			low, high := r.n(), r.n()
			if low > high {
				r.fail("empty range")
			}
			points = points && low == high && param == at
			at++
		})
		if post == 0 && ranges == 0 {
			r.fail("obligation requires nothing")
		}
		// scope 2 is an evaluation: the ranges state the arguments, and there is no precondition
		if r.within(1, 2, "scope") == 2 && (pre != 0 || post != 1 || !points) {
			r.fail("evaluation without its arguments")
		}
	case 9: // contract profile (ADR-554): a profile, the evaluation limits, every reference an obligation, in order
		profile()
		r.within(1, ^uint64(0), "evaluation steps")
		r.within(1, ^uint64(0), "call depth")
		r.within(1, 896<<10, "evaluation memory")
		at := uint64(0)
		if r.each(func() {
			start := r.p
			if r.n() != at {
				r.fail("reference list is not in order")
			}
			r.p = start
			r.build(8)
			at++
		}) != uint64(len(r.o.refs)) {
			r.fail("bad reference list")
		}
	default:
		r.fail("build form %d", form)
	}
}

func readObject(o *object, s *store) error {
	r := &reader{cursor: cursor{b: o.body}, o: o, s: s, used: map[uint64]bool{}}
	list := func(kinds ...uint64) {
		at := uint64(0)
		if r.each(func() {
			start := r.p
			if r.n() != at {
				r.fail("reference list is not in order")
			}
			r.p = start
			r.ref(kinds...)
			at++
		}) != uint64(len(o.refs)) {
			r.fail("bad reference list")
		}
	}
	signature := func() {
		r.ref(7)
		r.each(func() { r.ref(4) })
		r.each(func() { r.ref(4) })
	}
	switch o.kind {
	case 1:
		list(2)
	case 2:
		list(3, 4, 5, 6, 8, 11)
	case 3: // a graph with its interface, or one member of a recursion group (ADR-125)
		if g := r.ref(7, 8); g.kind == 8 {
			group := cursor{b: g.body}
			if members, e := group.uleb(); e != nil || r.n() >= members {
				r.fail("recursion group member")
			}
		} else {
			r.p = 0
			signature()
		}
	case 4:
		r.typeBody()
	case 5:
		_, e := verifyConstant(o, s)
		return e
	case 6:
		r.targetBody()
	case 7:
		r.graphBody()
	case 8:
		if r.each(signature) == 0 {
			r.fail("empty recursion group")
		}
	case 9:
		r.packageBody()
	case 10:
		r.buildBody()
	case 11:
		r.each(func() { r.ref(4) })
		r.each(func() { r.ref(4) })
		r.boolean()
		r.boolean()
	default:
		r.fail("object kind %d", o.kind)
	}
	if r.err == nil && r.p != len(r.b) {
		r.fail("trailing bytes")
	}
	if r.err == nil && len(r.used) != len(o.refs) {
		r.fail("unused reference")
	}
	return r.err
}

// readStore decodes each object; parseStore has already resolved every reference.
func readStore(s *store) error {
	for _, o := range s.objects {
		if e := readObject(o, s); e != nil {
			return fmt.Errorf("object %x (kind %d): %w", o.cid, o.kind, e)
		}
	}
	return nil
}

func report(path string, s *store, mode string) map[string]any {
	sh := sha256.Sum256(s.raw)
	b3 := blake3sum(s.raw)
	return map[string]any{"format": "xax-oi27-independent-check-v1", "mode": mode, "path": path, "root": hex.EncodeToString(s.root[:]), "objects": len(s.objects), "bytes": len(s.raw), "sha256": hex.EncodeToString(sh[:]), "blake3_256": hex.EncodeToString(b3[:])}
}
func main() {
	if len(os.Args) < 3 {
		fmt.Fprintln(os.Stderr, "usage: checker <container|read|verify|rewrite|hash> <input> [output|expected-root]")
		os.Exit(2)
	}
	mode, path := os.Args[1], os.Args[2]
	data, e := os.ReadFile(path)
	if e != nil {
		panic(e)
	}
	if mode == "hash" {
		d := blake3sum(data)
		fmt.Println(hex.EncodeToString(d[:]))
		return
	}
	s, e := parseStore(data)
	if e == nil && mode == "read" {
		e = readStore(s)
	} else if e == nil && mode != "container" {
		e = verifySemantics(s)
	}
	if e == nil && len(os.Args) >= 4 && mode != "rewrite" && os.Args[3] != "-" {
		if hex.EncodeToString(s.root[:]) != os.Args[3] {
			e = errors.New("expected root mismatch")
		}
	}
	if e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
	if mode == "rewrite" {
		if len(os.Args) != 4 {
			os.Exit(2)
		}
		out := emitStore(s)
		if e := os.WriteFile(os.Args[3], out, 0644); e != nil {
			panic(e)
		}
	}
	r := report(path, s, mode)
	enc, _ := json.Marshal(r)
	fmt.Println(string(enc))
}
