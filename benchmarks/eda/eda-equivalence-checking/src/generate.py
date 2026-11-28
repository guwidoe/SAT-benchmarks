#!/usr/bin/env python3
"""Deterministic generator for `eda-equivalence-checking`.

Generates 10 authentic Combinational & Sequential Equivalence Checking (CEC / SEC)
hardware miter benchmarks in Binary AIGER 1.9 (`aig-orig/*.aig.xz`) plus lossless
DIMACS CNF (`cnf-converted/*.cnf.xz`) and native-XOR XCNF (`xcnf-converted/*.xcnf.xz`):

  1.  `cec_adder_32b_bk_vs_sklansky`  (UNSAT) — 32-bit Brent-Kung vs. Sklansky parallel-prefix adder
  2.  `cec_adder_24b_csel_vs_cla`     (UNSAT) — 24-bit Carry-Select vs. Hierarchical CLA adder
  3.  `cec_adder_24b_buggy_carry`     (SAT)   — 24-bit Carry-Select vs. CLA with 1-gate block-4 carry bug
  4.  `cec_mult_8x8_booth_vs_dadda`   (UNSAT) — 8x8 Radix-4 Booth vs. Dadda-tree multiplier miter
  5.  `cec_mult_10x10_booth_vs_dadda` (UNSAT) — 10x10 Radix-4 Booth vs. Dadda-tree multiplier miter
  6.  `cec_mult_8x8_booth_bug`        (SAT)   — 8x8 Radix-4 Booth vs. Dadda with 1-bit sign-extension bug
  7.  `cec_alu_16b_opt_eq`            (UNSAT) — 16-bit RTL multi-op ALU vs. resource-shared synthesized ALU
  8.  `cec_alu_16b_opt_bug`           (SAT)   — 16-bit RTL vs. synthesized ALU with subtle SUB/SLT carry bug
  9.  `sec_retimed_mac_k4_eq`         (UNSAT) — 4-cycle SEC: unretimed vs. retimed 8-bit MAC pipeline
  10. `sec_retimed_mac_k6_bug`        (SAT)   — 6-cycle SEC: unretimed vs. mis-retimed 8-bit MAC pipeline

Zero external dependencies (Python 3 stdlib only). MIT License.
"""
from __future__ import annotations

import lzma
from pathlib import Path


def encode_uleb128(x: int) -> bytes:
    out = bytearray()
    while x >= 0x80:
        out.append((x & 0x7F) | 0x80)
        x >>= 7
    out.append(x)
    return bytes(out)


class AigBuilder:
    def __init__(self) -> None:
        self.next_var = 1
        self.input_vars: list[int] = []
        self.ands: dict[int, tuple[int, int]] = {}
        self.strash: dict[tuple[int, int], int] = {}
        self.xor_meta: dict[int, tuple[int, int, int, int]] = {}
        self.assertions: list[int] = []

    def new_input(self) -> int:
        v = self.next_var
        self.next_var += 1
        self.input_vars.append(v)
        return v << 1

    def new_word(self, w: int) -> list[int]:
        return [self.new_input() for _ in range(w)]

    @staticmethod
    def const_word(val: int, w: int) -> list[int]:
        return [1 if ((val >> i) & 1) else 0 for i in range(w)]

    def and2(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        if a == 1:
            return b
        if b == 1:
            return a
        if a == b:
            return a
        if a == (b ^ 1):
            return 0
        key = (a, b) if a > b else (b, a)
        hit = self.strash.get(key)
        if hit is not None:
            return hit
        v = self.next_var
        self.next_var += 1
        lit = v << 1
        self.ands[v] = key
        self.strash[key] = lit
        return lit

    def or2(self, a: int, b: int) -> int:
        return self.and2(a ^ 1, b ^ 1) ^ 1

    def xor2(self, a: int, b: int) -> int:
        if a == 0:
            return b
        if b == 0:
            return a
        if a == 1:
            return b ^ 1
        if b == 1:
            return a ^ 1
        if a == b:
            return 0
        if a == (b ^ 1):
            return 1
        g1 = self.and2(a, b)
        g2 = self.and2(a ^ 1, b ^ 1)
        out = self.and2(g1 ^ 1, g2 ^ 1)
        if out > 1 and (out & 1) == 0 and g1 > 1 and g2 > 1:
            self.xor_meta.setdefault(out >> 1, (a, b, g1 >> 1, g2 >> 1))
        return out

    def mux(self, s: int, t: int, e: int) -> int:
        if s == 1:
            return t
        if s == 0:
            return e
        if t == e:
            return t
        return self.or2(self.and2(s, t), self.and2(s ^ 1, e))

    def mux_word(self, s: int, t: list[int], e: list[int]) -> list[int]:
        return [self.mux(s, ti, ei) for ti, ei in zip(t, e)]

    def half_adder(self, a: int, b: int) -> tuple[int, int]:
        return self.xor2(a, b), self.and2(a, b)

    def full_adder(self, a: int, b: int, cin: int) -> tuple[int, int]:
        axb = self.xor2(a, b)
        return self.xor2(axb, cin), self.or2(self.and2(a, b), self.and2(cin, axb))

    def ripple_add(self, a: list[int], b: list[int], cin: int = 0) -> tuple[list[int], int]:
        s: list[int] = []
        c = cin
        for ai, bi in zip(a, b):
            si, c = self.full_adder(ai, bi, c)
            s.append(si)
        return s, c

    def and_all(self, lits: list[int]) -> int:
        if not lits:
            return 1
        cur = list(lits)
        while len(cur) > 1:
            nxt: list[int] = []
            for i in range(0, len(cur), 2):
                nxt.append(self.and2(cur[i], cur[i + 1]) if i + 1 < len(cur) else cur[i])
            cur = nxt
        return cur[0]

    def or_all(self, lits: list[int]) -> int:
        return self.and_all([l ^ 1 for l in lits]) ^ 1 if lits else 0

    def assert_miter_diff(self, a: list[int], b: list[int]) -> None:
        assert len(a) == len(b)
        self.assertions.append(self.or_all([self.xor2(x, y) for x, y in zip(a, b)]))

    def _compact_live(self) -> tuple[int, list[tuple[int, int]], int, dict[int, int]]:
        po_raw = self.and_all(self.assertions)
        needed: set[int] = set()
        if po_raw > 1:
            stack = [po_raw >> 1]
            while stack:
                v = stack.pop()
                if v in needed or v not in self.ands:
                    continue
                needed.add(v)
                r0, r1 = self.ands[v]
                if r0 > 1:
                    stack.append(r0 >> 1)
                if r1 > 1:
                    stack.append(r1 >> 1)

        remap: dict[int, int] = {iv: idx + 1 for idx, iv in enumerate(self.input_vars)}

        def rlit(l: int) -> int:
            return l if l <= 1 else ((remap[l >> 1] << 1) | (l & 1))

        live_ands: list[tuple[int, int]] = []
        next_id = len(self.input_vars) + 1
        for v in sorted(needed):
            r0, r1 = self.ands[v]
            m0, m1 = rlit(r0), rlit(r1)
            if m0 < m1:
                m0, m1 = m1, m0
            remap[v] = next_id
            live_ands.append((m0, m1))
            next_id += 1
        return len(self.input_vars), live_ands, rlit(po_raw), remap

    def export_all(
        self, aig_xz: Path, cnf_xz: Path, xcnf_xz: Path, comment: str
    ) -> tuple[int, int, int, int]:
        num_i, live_ands, po, remap = self._compact_live()
        num_a = len(live_ands)
        max_m = num_i + num_a

        buf = bytearray(f"aig {max_m} {num_i} 0 1 {num_a}\n{po}\n".encode("ascii"))
        for idx, (r0, r1) in enumerate(live_ands):
            lhs = (num_i + 1 + idx) << 1
            buf.extend(encode_uleb128(lhs - r0))
            buf.extend(encode_uleb128(r0 - r1))
        buf.extend(b"c\n" + comment.encode("ascii") + b"\n")
        aig_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(aig_xz, "wb", preset=6) as f:
            f.write(buf)

        def dlit(l: int) -> int:
            v = l >> 1
            return -v if (l & 1) else v

        cnf_clauses: list[tuple[int, ...]] = []
        if po == 0:
            cnf_clauses.append(())
        elif po > 1:
            cnf_clauses.append((dlit(po),))
        for idx, (r0, r1) in enumerate(live_ands):
            v = num_i + 1 + idx
            l0, l1 = dlit(r0), dlit(r1)
            cnf_clauses.append((-v, l0))
            cnf_clauses.append((-v, l1))
            cnf_clauses.append((v, -l0, -l1))

        cnf_lines = [f"c {ln}" for ln in comment.splitlines()]
        cnf_lines.append(f"p cnf {max_m} {len(cnf_clauses)}")
        for cl in cnf_clauses:
            cnf_lines.append(" ".join(str(x) for x in cl) + " 0")
        cnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(cnf_xz, "wb", preset=6) as f:
            f.write(("\n".join(cnf_lines) + "\n").encode("ascii"))

        fanout = [0] * (max_m + 1)
        if po > 1:
            fanout[po >> 1] += 1
        for r0, r1 in live_ands:
            if r0 > 1:
                fanout[r0 >> 1] += 1
            if r1 > 1:
                fanout[r1 >> 1] += 1

        skip_and: set[int] = set()
        xor_clauses: list[tuple[int, int, int]] = []
        for orig_v, (a_raw, b_raw, g1_raw, g2_raw) in self.xor_meta.items():
            if orig_v not in remap or g1_raw not in remap or g2_raw not in remap:
                continue
            if (a_raw > 1 and (a_raw >> 1) not in remap) or (b_raw > 1 and (b_raw >> 1) not in remap):
                continue
            v_new = remap[orig_v]
            g1_new = remap[g1_raw]
            g2_new = remap[g2_raw]
            if fanout[g1_new] == 1 and fanout[g2_new] == 1:
                skip_and.add(v_new)
                skip_and.add(g1_new)
                skip_and.add(g2_new)
                va = remap[a_raw >> 1]
                vb = remap[b_raw >> 1]
                rhs_flip = (a_raw & 1) ^ (b_raw & 1)
                lz = v_new if rhs_flip else -v_new
                xor_clauses.append((lz, va, vb))

        x_reg: list[tuple[int, ...]] = []
        if po == 0:
            x_reg.append(())
        elif po > 1:
            x_reg.append((dlit(po),))
        for idx, (r0, r1) in enumerate(live_ands):
            v = num_i + 1 + idx
            if v in skip_and:
                continue
            l0, l1 = dlit(r0), dlit(r1)
            x_reg.append((-v, l0))
            x_reg.append((-v, l1))
            x_reg.append((v, -l0, -l1))

        xcnf_lines = [f"c {ln}" for ln in comment.splitlines()]
        xcnf_lines.append(f"c XCNF conversion: extracted {len(xor_clauses)} native XOR clauses")
        xcnf_lines.append(f"p cnf {max_m} {len(x_reg) + len(xor_clauses)}")
        for cl in x_reg:
            xcnf_lines.append(" ".join(str(x) for x in cl) + " 0")
        for lx, ly, lz in xor_clauses:
            xcnf_lines.append(f"x {lx} {ly} {lz} 0")
        xcnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(xcnf_xz, "wb", preset=6) as f:
            f.write(("\n".join(xcnf_lines) + "\n").encode("ascii"))
        return num_i, num_a, max_m, len(cnf_clauses)


# ============================================================================
# Parallel-Prefix Adders: Brent-Kung vs. Sklansky & Carry-Select vs. CLA
# ============================================================================

def brent_kung_add(aig: AigBuilder, a: list[int], b: list[int]) -> list[int]:
    n = len(a)
    p0 = [aig.xor2(a[i], b[i]) for i in range(n)]
    p = list(p0)
    g = [aig.and2(a[i], b[i]) for i in range(n)]

    # Up-sweep (reduce tree)
    step = 1
    while step < n:
        for i in range(2 * step - 1, n, 2 * step):
            g[i] = aig.or2(g[i], aig.and2(p[i], g[i - step]))
            p[i] = aig.and2(p[i], p[i - step])
        step <<= 1

    # Down-sweep (expand tree)
    step >>= 1
    while step >= 1:
        for i in range(3 * step - 1, n, 2 * step):
            g[i] = aig.or2(g[i], aig.and2(p[i], g[i - step]))
            p[i] = aig.and2(p[i], p[i - step])
        step >>= 1

    out = [p0[0]] + [aig.xor2(p0[i], g[i - 1]) for i in range(1, n)] + [g[n - 1]]
    return out


def sklansky_add(aig: AigBuilder, a: list[int], b: list[int]) -> list[int]:
    n = len(a)
    p0 = [aig.xor2(a[i], b[i]) for i in range(n)]
    p = list(p0)
    g = [aig.and2(a[i], b[i]) for i in range(n)]

    step = 1
    while step < n:
        ng = list(g)
        np = list(p)
        for base in range(0, n, 2 * step):
            src = base + step - 1
            for i in range(base + step, min(base + 2 * step, n)):
                ng[i] = aig.or2(g[i], aig.and2(p[i], g[src]))
                np[i] = aig.and2(p[i], p[src])
        g, p = ng, np
        step <<= 1

    return [p0[0]] + [aig.xor2(p0[i], g[i - 1]) for i in range(1, n)] + [g[n - 1]]


def cla_4bit_block(aig: AigBuilder, a: list[int], b: list[int], cin: int) -> tuple[list[int], int, int, int]:
    p = [aig.xor2(a[i], b[i]) for i in range(4)]
    g = [aig.and2(a[i], b[i]) for i in range(4)]
    c = [cin, 0, 0, 0, 0]
    c[1] = aig.or2(g[0], aig.and2(p[0], cin))
    c[2] = aig.or2(g[1], aig.or2(aig.and2(p[1], g[0]), aig.and_all([p[1], p[0], cin])))
    c[3] = aig.or2(
        g[2],
        aig.or2(
            aig.and2(p[2], g[1]),
            aig.or2(aig.and_all([p[2], p[1], g[0]]), aig.and_all([p[2], p[1], p[0], cin])),
        ),
    )
    gp = aig.and_all(p)
    gg = aig.or_all([
        g[3],
        aig.and2(p[3], g[2]),
        aig.and_all([p[3], p[2], g[1]]),
        aig.and_all([p[3], p[2], p[1], g[0]]),
    ])
    c[4] = aig.or2(gg, aig.and2(gp, cin))
    sums = [aig.xor2(p[i], c[i]) for i in range(4)]
    return sums, c[4], gp, gg


def hierarchical_cla_add(aig: AigBuilder, a: list[int], b: list[int], bug_block4: bool = False) -> list[int]:
    n = len(a)
    assert n % 4 == 0
    nb = n // 4
    gp_list: list[int] = []
    gg_list: list[int] = []
    # First compute block group P/G
    for blk in range(nb):
        aa = a[4 * blk : 4 * blk + 4]
        bb = b[4 * blk : 4 * blk + 4]
        p = [aig.xor2(aa[i], bb[i]) for i in range(4)]
        g = [aig.and2(aa[i], bb[i]) for i in range(4)]
        gp = aig.and_all(p)
        gg = aig.or_all([
            g[3],
            aig.and2(p[3], g[2]),
            aig.and_all([p[3], p[2], g[1]]),
            aig.and_all([p[3], p[2], p[1], g[0]]),
        ])
        gp_list.append(gp)
        gg_list.append(gg)

    # Compute block carries
    bc = [0] * (nb + 1)
    for blk in range(nb):
        gp_use = gp_list[blk]
        if bug_block4 and blk == 4:
            # Subtle 1-gate bug: drops bit 0 of block-4 group-propagate when prior carry is 1!
            gp_use = aig.and2(gp_use, a[16] ^ 1)
        bc[blk + 1] = aig.or2(gg_list[blk], aig.and2(gp_use, bc[blk]))

    out: list[int] = []
    for blk in range(nb):
        sums, _, _, _ = cla_4bit_block(aig, a[4 * blk : 4 * blk + 4], b[4 * blk : 4 * blk + 4], bc[blk])
        out.extend(sums)
    out.append(bc[nb])
    return out


def carry_select_add(aig: AigBuilder, a: list[int], b: list[int]) -> list[int]:
    n = len(a)
    assert n % 4 == 0
    out, carry = aig.ripple_add(a[:4], b[:4], 0)
    for blk in range(1, n // 4):
        aa = a[4 * blk : 4 * blk + 4]
        bb = b[4 * blk : 4 * blk + 4]
        s0, c0 = aig.ripple_add(aa, bb, 0)
        s1, c1 = aig.ripple_add(aa, bb, 1)
        out.extend(aig.mux_word(carry, s1, s0))
        carry = aig.mux(carry, c1, c0)
    out.append(carry)
    return out


# ============================================================================
# Multipliers: Dadda-Tree vs. Unsigned Radix-4 Modified Booth
# ============================================================================

def dadda_reduce(aig: AigBuilder, cols: list[list[int]], out_w: int) -> list[int]:
    # Classic Dadda sequence: 2, 3, 4, 6, 9, 13, 19, 28...
    d_seq = [2]
    while d_seq[-1] < max((len(c) for c in cols), default=2):
        d_seq.append((d_seq[-1] * 3) // 2)
    targets = [d for d in reversed(d_seq) if d < max((len(c) for c in cols), default=2)]
    for target in targets:
        for col in range(out_w):
            while len(cols[col]) > target:
                if len(cols[col]) - target >= 2:
                    a, b, c = cols[col].pop(0), cols[col].pop(0), cols[col].pop(0)
                    s, co = aig.full_adder(a, b, c)
                    cols[col].append(s)
                    if col + 1 < out_w:
                        cols[col + 1].append(co)
                else:
                    a, b = cols[col].pop(0), cols[col].pop(0)
                    s, co = aig.half_adder(a, b)
                    cols[col].append(s)
                    if col + 1 < out_w:
                        cols[col + 1].append(co)
    row0 = [cols[c][0] if len(cols[c]) >= 1 else 0 for c in range(out_w)]
    row1 = [cols[c][1] if len(cols[c]) >= 2 else 0 for c in range(out_w)]
    s, _ = aig.ripple_add(row0, row1, 0)
    return s


def mult_dadda(aig: AigBuilder, x: list[int], y: list[int]) -> list[int]:
    w = len(x)
    out_w = 2 * w
    cols: list[list[int]] = [[] for _ in range(out_w)]
    for j in range(w):
        for i in range(w):
            cols[i + j].append(aig.and2(x[i], y[j]))
    return dadda_reduce(aig, cols, out_w)


def mult_booth_radix4(aig: AigBuilder, x: list[int], y: list[int], inject_bug: bool = False) -> list[int]:
    """Unsigned Radix-4 Modified Booth multiplier (using 2's complement zero-extended y)."""
    w = len(x)
    out_w = 2 * w
    # Extend multiplier y with a leading 0 bit and trailing 0 bit for unsigned Radix-4 Booth
    # Groups: (y_{2k+1}, y_{2k}, y_{2k-1}) for k = 0 .. ceil((w+1)/2)-1
    y_ext = [0] + list(y) + [0, 0, 0]
    x_ext = list(x) + [0]  # (w+1)-bit unsigned multiplicand so 2*X fits in w+1 bits? Wait: 2*X needs w+2 bits!
    x_pad = list(x) + [0, 0]  # length w + 2

    cols: list[list[int]] = [[] for _ in range(out_w)]
    n_groups = (w + 2) // 2
    for g in range(n_groups):
        shift = 2 * g
        ym1 = y_ext[2 * g]
        y0 = y_ext[2 * g + 1]
        y1 = y_ext[2 * g + 2]

        # Booth digit d in {-2, -1, 0, +1, +2}:
        # neg = y1 & !(y0 & ym1)
        # mag1 = y0 ^ ym1
        # mag2 = (y1 & !y0 & !ym1) | (!y1 & y0 & ym1)
        neg = aig.and2(y1, aig.and2(y0, ym1) ^ 1)
        mag1 = aig.xor2(y0, ym1)
        mag2 = aig.or2(aig.and_all([y1, y0 ^ 1, ym1 ^ 1]), aig.and_all([y1 ^ 1, y0, ym1]))

        # Form unsigned shifted magnitude M = mag1 * X + mag2 * (2*X), then apply two's complement if neg:
        # signed_pp = (M ^ neg_mask) + neg  (sign-extended to out_w - shift bits!)
        rem = out_w - shift
        for b in range(rem):
            x_cur = x_pad[b] if b < len(x_pad) else 0
            x_prev = x_pad[b - 1] if 0 < b <= len(x_pad) else 0
            raw_bit = aig.or2(aig.and2(mag1, x_cur), aig.and2(mag2, x_prev))
            if inject_bug and g == 3 and b == 4:
                # Subtle rare bug: flips bit 4 of Booth group 3 only when mag2 & neg & x[w-1]!
                trig = aig.and_all([mag2, neg, x[w - 1], y[0]])
                raw_bit = aig.xor2(raw_bit, trig)
            pp_bit = aig.xor2(raw_bit, neg)
            cols[shift + b].append(pp_bit)
        if shift < out_w:
            cols[shift].append(neg)

    return dadda_reduce(aig, cols, out_w)


# ============================================================================
# 16-bit Multi-Op ALU CEC & Retimed MAC SEC
# ============================================================================

def build_alu_16b_miter(buggy: bool) -> AigBuilder:
    aig = AigBuilder()
    w = 16
    a = aig.new_word(w)
    b = aig.new_word(w)
    op = aig.new_word(3)  # 0:ADD, 1:SUB, 2:XOR, 3:AND, 4:SHL, 5:ROTR, 6:SLT_u, 7:PASS_B
    shamt = aig.new_word(4)

    # Golden behavioral RTL ALU
    add_g, _ = aig.ripple_add(a, b, 0)
    sub_g, sub_cout_g = aig.ripple_add(a, [bi ^ 1 for bi in b], 1)
    xor_g = [aig.xor2(a[i], b[i]) for i in range(w)]
    and_g = [aig.and2(a[i], b[i]) for i in range(w)]
    # Behavioral shift-left by shamt (cascaded 1/2/4/8)
    shl_g = list(a)
    for k in range(4):
        d = 1 << k
        shl_g = aig.mux_word(shamt[k], [0] * d + shl_g[: w - d], shl_g)
    # Behavioral rotate-right by shamt
    rot_g = list(a)
    for k in range(4):
        d = 1 << k
        rot_g = aig.mux_word(shamt[k], rot_g[d:] + rot_g[:d], rot_g)
    # Unsigned set-less-than: a < b iff sub_cout == 0
    slt_g = [sub_cout_g ^ 1] + [0] * (w - 1)

    g_mux01 = aig.mux_word(op[0], sub_g, add_g)
    g_mux23 = aig.mux_word(op[0], and_g, xor_g)
    g_mux45 = aig.mux_word(op[0], rot_g, shl_g)
    g_mux67 = aig.mux_word(op[0], b, slt_g)
    g_lo = aig.mux_word(op[1], g_mux23, g_mux01)
    g_hi = aig.mux_word(op[1], g_mux67, g_mux45)
    out_gold = aig.mux_word(op[2], g_hi, g_lo)

    # Synthesized resource-shared ALU:
    # Single shared adder/subtractor using Brent-Kung prefix logic for ADD, SUB, and SLT!
    is_sub_or_slt = aig.or2(
        aig.and_all([op[2] ^ 1, op[1] ^ 1, op[0]]),  # op == 1 (SUB)
        aig.and_all([op[2], op[1], op[0] ^ 1]),      # op == 6 (SLT)
    )
    b_eff = [aig.xor2(bi, is_sub_or_slt) for bi in b]
    cin_eff = is_sub_or_slt
    if buggy:
        # Subtle bug: drops carry-in on SLT when a[15] == b[15] == 1 and shamt == 0xF!
        bug_cond = aig.and_all([op[2], op[1], op[0] ^ 1, a[15], b[15]] + shamt)
        cin_eff = aig.and2(cin_eff, bug_cond ^ 1)
    # Add `a + b_eff + cin_eff` via Sklansky + carry-in fold
    # Carry-in absorbed via `g0_eff = (a0 & b0) | ((a0 ^ b0) & cin)`
    p0 = [aig.xor2(a[i], b_eff[i]) for i in range(w)]
    g0 = [aig.and2(a[i], b_eff[i]) for i in range(w)]
    g0[0] = aig.or2(g0[0], aig.and2(p0[0], cin_eff))
    p = list(p0)
    g = list(g0)
    step = 1
    while step < w:
        ng, np = list(g), list(p)
        for base in range(0, w, 2 * step):
            src = base + step - 1
            for i in range(base + step, min(base + 2 * step, w)):
                ng[i] = aig.or2(g[i], aig.and2(p[i], g[src]))
                np[i] = aig.and2(p[i], p[src])
        g, p = ng, np
        step <<= 1
    shared_sum = [aig.xor2(p0[0], cin_eff)] + [aig.xor2(p0[i], g[i - 1]) for i in range(1, w)]
    shared_cout = g[w - 1]

    # Unified bit-reversal shifter for BOTH SHL and ROTR!
    is_rot = op[0]
    sh_in = aig.mux_word(is_rot, a, list(reversed(a)))
    sh_cur = sh_in
    for k in range(4):
        d = 1 << k
        fill = sh_cur[:d]
        shifted = sh_cur[d:] + [aig.and2(is_rot, f) for f in fill]
        sh_cur = aig.mux_word(shamt[k], shifted, sh_cur)
    sh_out = aig.mux_word(is_rot, sh_cur, list(reversed(sh_cur)))

    slt_s = [shared_cout ^ 1] + [0] * (w - 1)
    s_mux23 = aig.mux_word(op[0], [aig.and2(a[i], b[i]) for i in range(w)], [aig.xor2(a[i], b[i]) for i in range(w)])
    s_mux67 = aig.mux_word(op[0], b, slt_s)
    s_lo = aig.mux_word(op[1], s_mux23, shared_sum)
    s_hi = aig.mux_word(op[1], s_mux67, sh_out)
    out_synth = aig.mux_word(op[2], s_hi, s_lo)

    aig.assert_miter_diff(out_gold, out_synth)
    return aig


def build_sec_retimed_mac(cycles: int, buggy: bool) -> AigBuilder:
    """SEC miter comparing unretimed 8-bit MAC vs. retimed pipeline over `cycles` clock frames."""
    aig = AigBuilder()
    acc_g = aig.const_word(0, 16)
    acc_r = aig.const_word(0, 16)
    # Retimed pipeline splits multiplication into partial-product register stage (1 cycle latency)
    # To align outputs identically at every frame t >= 1, golden delays output by 1 register too!
    gold_out_reg = aig.const_word(0, 16)
    pipe_prod_reg = aig.const_word(0, 16)
    diffs: list[int] = []

    for t in range(cycles):
        x = aig.new_word(8)
        y = aig.new_word(8)
        en = aig.new_input()

        # Golden: Dadda multiply + ripple accumulate, output registered by 1 cycle
        prod_g = mult_dadda(aig, x, y)
        next_acc_g, _ = aig.ripple_add(acc_g, prod_g, 0)
        acc_g_next = aig.mux_word(en, next_acc_g, acc_g)
        out_g = gold_out_reg
        gold_out_reg = acc_g_next
        acc_g = acc_g_next

        # Retimed: registers `en ? booth(x, y) : 0` first, then accumulates in next stage via Brent-Kung!
        prod_r = mult_booth_radix4(aig, x, y, inject_bug=False)
        gated_p = [aig.and2(en, b) for b in prod_r]
        if buggy and t == cycles - 2:
            # Subtle retiming reset/flush bug on frame cycles-2 when high-order bits are active
            trig = aig.and_all([en, x[7], y[7], acc_r[12]])
            gated_p[3] = aig.xor2(gated_p[3], trig)
        acc_r_next = brent_kung_add(aig, acc_r, pipe_prod_reg)[:16]
        out_r = acc_r_next
        pipe_prod_reg = gated_p
        acc_r = acc_r_next

        if t >= 1:
            diffs.append(aig.or_all([aig.xor2(out_g[i], out_r[i]) for i in range(16)]))

    aig.assertions.append(aig.or_all(diffs))
    return aig


def main() -> None:
    suite = Path(__file__).resolve().parent.parent
    specs: list[tuple[str, str, AigBuilder]] = []

    # 1. 32-bit Brent-Kung vs Sklansky
    g = AigBuilder()
    a32, b32 = g.new_word(32), g.new_word(32)
    g.assert_miter_diff(brent_kung_add(g, a32, b32), sklansky_add(g, a32, b32))
    specs.append(("cec_adder_32b_bk_vs_sklansky", "UNSAT", g))

    # 2. 24-bit Carry-Select vs CLA (UNSAT)
    g = AigBuilder()
    a24, b24 = g.new_word(24), g.new_word(24)
    g.assert_miter_diff(carry_select_add(g, a24, b24), hierarchical_cla_add(g, a24, b24, False))
    specs.append(("cec_adder_24b_csel_vs_cla", "UNSAT", g))

    # 3. 24-bit Carry-Select vs Buggy CLA (SAT)
    g = AigBuilder()
    a24, b24 = g.new_word(24), g.new_word(24)
    g.assert_miter_diff(carry_select_add(g, a24, b24), hierarchical_cla_add(g, a24, b24, True))
    specs.append(("cec_adder_24b_buggy_carry", "SAT", g))

    # 4-6. Booth Radix-4 vs Dadda Multipliers (8x8 UNSAT, 10x10 UNSAT, 8x8 SAT bug)
    for w, bug, name, exp in [
        (8, False, "cec_mult_8x8_booth_vs_dadda", "UNSAT"),
        (10, False, "cec_mult_10x10_booth_vs_dadda", "UNSAT"),
        (8, True, "cec_mult_8x8_booth_bug", "SAT"),
    ]:
        g = AigBuilder()
        x, y = g.new_word(w), g.new_word(w)
        g.assert_miter_diff(mult_booth_radix4(g, x, y, inject_bug=bug), mult_dadda(g, x, y))
        specs.append((name, exp, g))

    # 7-8. 16-bit Multi-Op ALU CEC
    specs.append(("cec_alu_16b_opt_eq", "UNSAT", build_alu_16b_miter(False)))
    specs.append(("cec_alu_16b_opt_bug", "SAT", build_alu_16b_miter(True)))

    # 9-10. Retimed MAC SEC
    specs.append(("sec_retimed_mac_k4_eq", "UNSAT", build_sec_retimed_mac(4, False)))
    specs.append(("sec_retimed_mac_k6_bug", "SAT", build_sec_retimed_mac(6, True)))

    exp_rows: list[str] = []
    for name, expected, aig in sorted(specs, key=lambda x: x[0]):
        comment = f"benchmark={name}\ncollection=eda-equivalence-checking\nexpected={expected}\norigin=AIG"
        ni, na, nv, nc = aig.export_all(
            suite / "aig-orig" / f"{name}.aig.xz",
            suite / "cnf-converted" / f"{name}.cnf.xz",
            suite / "xcnf-converted" / f"{name}.xcnf.xz",
            comment,
        )
        exp_rows.append(f"{name}.aig\t{expected}")
        print(f"  {name:32s} {expected:5s}  I={ni:4d}  ANDs={na:6d}  CNF=({nv}v, {nc}c)")
    (suite / "expected.tsv").write_text("\n".join(exp_rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
