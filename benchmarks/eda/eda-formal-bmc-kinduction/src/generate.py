#!/usr/bin/env python3
"""Deterministic generator for `eda-formal-bmc-kinduction`.

Generates 8 authentic sequential hardware Formal Verification benchmarks in
Binary AIGER 1.9 (`aig-orig/*.aig.xz`) plus lossless DIMACS CNF
(`cnf-converted/*.cnf.xz`) and native-XOR CryptoMiniSat XCNF
(`xcnf-converted/*.xcnf.xz`):

  1. `bmc_pipe_alu_bug_k8`      (SAT)   — 8-cycle BMC of 16-bit 3-stage ALU pipeline with bypass bug
  2. `bmc_pipe_alu_bug_k12`     (SAT)   — 12-cycle BMC of 16-bit 4-stage ALU pipeline with stall/bypass bug
  3. `kind_pipe_alu_safe_k6`    (UNSAT) — 6-step k-induction safety proof of fixed 16-bit ALU pipeline
  4. `kind_pipe_alu_safe_k10`   (UNSAT) — 10-step k-induction safety proof of fixed 16-bit saturating ALU pipeline
  5. `bmc_fifo_overflow_k10`    (SAT)   — 10-cycle BMC of 8-entry circular ring-buffer FIFO wrap bug
  6. `bmc_fifo_overflow_k14`    (SAT)   — 14-cycle BMC of 12-entry dual-watermark ring-buffer FIFO wrap bug
  7. `kind_fifo_inv_k8`         (UNSAT) — 8-step k-induction invariant proof of corrected circular FIFO
  8. `kind_arbiter_mutex_k8`    (UNSAT) — 8-step k-induction mutual-exclusion + token-ring arbiter proof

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
    """Hash-consed combinational AIGER 1.9 builder with native 3-AND XOR tracking."""

    def __init__(self) -> None:
        self.num_inputs: int = 0
        # Gates indexed 0..A-1; gate i has var = (placeholder) mapped at export time.
        # Internally we allocate unified variable IDs 1..N (inputs and ANDs interleaved,
        # compacted & topologically renumbered cleanly into 1..I, I+1..I+A on export!).
        self.next_var: int = 1
        self.input_vars: list[int] = []
        self.ands: dict[int, tuple[int, int]] = {}
        self.strash: dict[tuple[int, int], int] = {}
        # Track canonical XOR gates: out_var -> (a_lit, b_lit, g1_var, g2_var)
        self.xor_meta: dict[int, tuple[int, int, int, int]] = {}
        self.assertions: list[int] = []

    def new_input(self) -> int:
        v = self.next_var
        self.next_var += 1
        self.input_vars.append(v)
        self.num_inputs += 1
        return v << 1

    def new_word(self, width: int) -> list[int]:
        return [self.new_input() for _ in range(width)]

    @staticmethod
    def const_word(val: int, width: int) -> list[int]:
        return [1 if ((val >> i) & 1) else 0 for i in range(width)]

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

    def full_adder(self, a: int, b: int, cin: int) -> tuple[int, int]:
        axb = self.xor2(a, b)
        s = self.xor2(axb, cin)
        cout = self.or2(self.and2(a, b), self.and2(cin, axb))
        return s, cout

    def add_word(self, a: list[int], b: list[int], cin: int = 0) -> tuple[list[int], int]:
        out: list[int] = []
        c = cin
        for ai, bi in zip(a, b):
            s, c = self.full_adder(ai, bi, c)
            out.append(s)
        return out, c

    def sub_word(self, a: list[int], b: list[int]) -> tuple[list[int], int]:
        return self.add_word(a, [bi ^ 1 for bi in b], 1)

    def xor_word(self, a: list[int], b: list[int]) -> list[int]:
        return [self.xor2(ai, bi) for ai, bi in zip(a, b)]

    def and_word(self, a: list[int], b: list[int]) -> list[int]:
        return [self.and2(ai, bi) for ai, bi in zip(a, b)]

    def eq_word(self, a: list[int], b: list[int]) -> int:
        eqs = [self.xor2(ai, bi) ^ 1 for ai, bi in zip(a, b)]
        return self.and_all(eqs)

    def eq_const(self, a: list[int], val: int) -> int:
        return self.and_all([ai if ((val >> i) & 1) else (ai ^ 1) for i, ai in enumerate(a)])

    def uge_word(self, a: list[int], b: list[int]) -> int:
        # unsigned a >= b iff a - b has carry-out == 1
        _, cout = self.sub_word(a, b)
        return cout

    def and_all(self, lits: list[int]) -> int:
        if not lits:
            return 1
        cur = list(lits)
        while len(cur) > 1:
            nxt: list[int] = []
            for i in range(0, len(cur), 2):
                if i + 1 < len(cur):
                    nxt.append(self.and2(cur[i], cur[i + 1]))
                else:
                    nxt.append(cur[i])
            cur = nxt
        return cur[0]

    def or_all(self, lits: list[int]) -> int:
        if not lits:
            return 0
        return self.and_all([l ^ 1 for l in lits]) ^ 1

    def assert_true(self, lit: int) -> None:
        self.assertions.append(lit)

    def _compact_live(self) -> tuple[int, list[tuple[int, int]], int, dict[int, int]]:
        """Reverse-COI compact into canonical AIGER numbering: 1..I inputs, I+1..I+A ANDs."""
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

        # Keep ALL declared primary inputs 1..I in order so input count matches design.
        remap: dict[int, int] = {}
        for idx, iv in enumerate(self.input_vars):
            remap[iv] = idx + 1

        def rlit(l: int) -> int:
            if l <= 1:
                return l
            return (remap[l >> 1] << 1) | (l & 1)

        live_ands: list[tuple[int, int]] = []
        next_id = len(self.input_vars) + 1
        for v in sorted(needed):
            r0, r1 = self.ands[v]
            m0 = rlit(r0)
            m1 = rlit(r1)
            if m0 < m1:
                m0, m1 = m1, m0
            remap[v] = next_id
            live_ands.append((m0, m1))
            next_id += 1

        po = rlit(po_raw)
        return len(self.input_vars), live_ands, po, remap

    def export_all(
        self,
        aig_xz: Path,
        cnf_xz: Path,
        xcnf_xz: Path,
        comment: str,
    ) -> tuple[int, int, int, int]:
        """Write Binary AIGER 1.9, Tseitin CNF, and native-XOR XCNF (all .xz)."""
        num_i, live_ands, po, remap = self._compact_live()
        num_a = len(live_ands)
        max_m = num_i + num_a

        # 1. Binary AIGER 1.9
        buf = bytearray(f"aig {max_m} {num_i} 0 1 {num_a}\n{po}\n".encode("ascii"))
        for idx, (r0, r1) in enumerate(live_ands):
            lhs = (num_i + 1 + idx) << 1
            assert lhs > r0 >= r1
            buf.extend(encode_uleb128(lhs - r0))
            buf.extend(encode_uleb128(r0 - r1))
        buf.extend(b"c\n" + comment.encode("ascii") + b"\n")
        aig_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(aig_xz, "wb", preset=6) as f:
            f.write(buf)

        # Helper to map AIGER literal -> DIMACS signed int
        def dlit(l: int) -> int:
            v = l >> 1
            return -v if (l & 1) else v

        # Build CNF clauses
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

        # Build XCNF: collapse clean 3-AND XORs whose internal g1/g2 are only used by the XOR gate
        # Count fanout in live_ands + po
        fanout = [0] * (max_m + 1)
        if po > 1:
            fanout[po >> 1] += 1
        for r0, r1 in live_ands:
            if r0 > 1:
                fanout[r0 >> 1] += 1
            if r1 > 1:
                fanout[r1 >> 1] += 1

        # Map remapped XORs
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
                # z = (va^sa) ^ (vb^sb) <=> z ^ va ^ vb == rhs_flip
                # x l1 l2 l3 0 asserts l1^l2^l3 == 1 => negate z when rhs_flip == 0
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
        xcnf_lines.append(
            f"c XCNF conversion: extracted {len(xor_clauses)} native XOR clauses"
        )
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
# 1. Pipelined 16-bit ALU + Accumulator BMC (SAT) & k-Induction (UNSAT)
# ============================================================================

def alu_step(
    aig: AigBuilder,
    acc: list[int],
    imm: list[int],
    op0: int,
    op1: int,
    saturate: bool = False,
) -> tuple[list[int], int]:
    """16-bit ALU: 00=ADD, 01=SUB, 10=XOR, 11=ROTL1+ADD."""
    w = len(acc)
    sum_add, c_add = aig.add_word(acc, imm, 0)
    sum_sub, _ = aig.sub_word(acc, imm)
    xor_r = aig.xor_word(acc, imm)
    rot1 = [acc[w - 1]] + acc[: w - 1]
    sum_rot, _ = aig.add_word(rot1, imm, 0)
    if saturate:
        max_w = aig.const_word((1 << w) - 1, w)
        sum_add = aig.mux_word(c_add, max_w, sum_add)
    lo = aig.mux_word(op0, sum_sub, sum_add)
    hi = aig.mux_word(op0, sum_rot, xor_r)
    return aig.mux_word(op1, hi, lo), c_add


def build_pipe_alu_bmc(cycles: int, deep_bug: bool) -> AigBuilder:
    """BMC comparing ISA spec accumulator vs. pipelined ALU with a subtle bypass hazard bug."""
    aig = AigBuilder()
    w = 16
    spec_acc = aig.const_word(0x1357, w)
    pipe_acc = aig.const_word(0x1357, w)
    # Pipeline forwarding latches
    prev_val = aig.const_word(0x1357, w)
    prev_was_add = 0
    prev_carry = 0
    prev_op_cnt = aig.const_word(0, 4)

    divergences: list[int] = []
    for t in range(cycles):
        imm = aig.new_word(w)
        op0 = aig.new_input()
        op1 = aig.new_input()
        is_add = aig.and2(op0 ^ 1, op1 ^ 1)

        # Architectural golden reference
        next_spec, c_spec = alu_step(aig, spec_acc, imm, op0, op1)

        # Pipelined implementation: feeds `pipe_acc` unless corner-case bypass bug fires!
        # Bug condition: back-to-back ADD with prior carry overflow AND counter threshold reached
        # (forces BMC to synthesize a multi-cycle valid arithmetic trace reaching overflow!).
        cnt_ok = aig.uge_word(prev_op_cnt, aig.const_word(6 if deep_bug else 3, 4))
        msb_match = aig.and2(imm[w - 1], pipe_acc[w - 2])
        bug_fire = aig.and_all([is_add, prev_was_add, prev_carry, cnt_ok, msb_match])
        # Faulty bypass accidentally uses stale `prev_val` instead of `pipe_acc` on bit 0..3
        bypass_in = [
            aig.mux(bug_fire, prev_val[i], pipe_acc[i]) if i < 4 else pipe_acc[i]
            for i in range(w)
        ]
        next_pipe, c_pipe = alu_step(aig, bypass_in, imm, op0, op1)

        # Update consecutive-ADD counter
        inc_cnt, _ = aig.add_word(prev_op_cnt, aig.const_word(1, 4))
        next_cnt = aig.mux_word(is_add, inc_cnt, aig.const_word(0, 4))

        diff = aig.eq_word(next_spec, next_pipe) ^ 1
        divergences.append(diff)

        prev_val = pipe_acc
        spec_acc = next_spec
        pipe_acc = next_pipe
        prev_was_add = is_add
        prev_carry = c_pipe
        prev_op_cnt = next_cnt
        _ = c_spec

    aig.assert_true(aig.or_all(divergences))
    return aig


def build_pipe_alu_kinduction(k: int, saturate: bool) -> AigBuilder:
    """k-Induction step proving a fixed 16-bit pipelined ALU matches ISA spec from ANY safe state."""
    aig = AigBuilder()
    w = 16
    # Arbitrary symbolic initial states (k-induction step starts from unconstrained state!)
    spec_acc = aig.new_word(w)
    pipe_acc = aig.new_word(w)
    # Invariant: spec_acc == pipe_acc holds for frames 0..k-1; assert violation at frame k!
    for step in range(k):
        aig.assert_true(aig.eq_word(spec_acc, pipe_acc))
        imm = aig.new_word(w)
        op0 = aig.new_input()
        op1 = aig.new_input()

        # Golden reference: standard ALU
        next_spec, _ = alu_step(aig, spec_acc, imm, op0, op1, saturate=saturate)

        # Synthesized pipelined ALU: uses inverted-operand subtraction & Kogge-Stone-like carry-skip
        # split for ADD, structurally different from ripple-carry `alu_step`!
        # Split 16-bit ADD into two 8-bit carry-select halves
        lo_sum, lo_c = aig.add_word(pipe_acc[:8], imm[:8], 0)
        hi_s0, hi_c0 = aig.add_word(pipe_acc[8:], imm[8:], 0)
        hi_s1, hi_c1 = aig.add_word(pipe_acc[8:], imm[8:], 1)
        csel_sum = lo_sum + aig.mux_word(lo_c, hi_s1, hi_s0)
        csel_c = aig.mux(lo_c, hi_c1, hi_c0)
        if saturate:
            csel_sum = aig.mux_word(csel_c, aig.const_word(0xFFFF, w), csel_sum)

        # SUB via De Morgan / two's complement
        sub_r, _ = aig.sub_word(pipe_acc, imm)
        xor_r = aig.xor_word(pipe_acc, imm)
        rot1 = [pipe_acc[w - 1]] + pipe_acc[: w - 1]
        rot_r, _ = aig.add_word(rot1, imm, 0)
        lo = aig.mux_word(op0, sub_r, csel_sum)
        hi = aig.mux_word(op0, rot_r, xor_r)
        next_pipe = aig.mux_word(op1, hi, lo)

        spec_acc = next_spec
        pipe_acc = next_pipe

    # Assert safety violation at frame k -> UNSAT proves k-inductive equivalence!
    aig.assert_true(aig.eq_word(spec_acc, pipe_acc) ^ 1)
    return aig


# ============================================================================
# 2. Circular Ring-Buffer FIFO Controller BMC (SAT) & k-Induction (UNSAT)
# ============================================================================

def build_fifo_bmc_bug(depth_bits: int, cycles: int, dual_watermark: bool) -> AigBuilder:
    """BMC of circular ring-buffer FIFO with simultaneous push+pop wrap-around bug."""
    aig = AigBuilder()
    # Pointer width = depth_bits + 1 (MSB is wrap parity bit)
    pw = depth_bits + 1
    cap = 1 << depth_bits
    wr = aig.const_word(0, pw)
    rd = aig.const_word(0, pw)
    # Shadow exact occupancy counter (ground-truth reference model)
    occ = aig.const_word(0, pw)

    bad_events: list[int] = []
    for _ in range(cycles):
        push_req = aig.new_input()
        pop_req = aig.new_input()

        # True full / empty flags from pointers
        lo_eq = aig.eq_word(wr[:depth_bits], rd[:depth_bits])
        msb_diff = aig.xor2(wr[depth_bits], rd[depth_bits])
        is_full = aig.and2(lo_eq, msb_diff)
        is_empty = aig.and2(lo_eq, msb_diff ^ 1)

        # Subtle RTL bug: when FIFO is full AND `wr` reaches target wrap slot (`1` for k10 -> exact
        # 10-cycle min trace; `5` for k14 -> exact 14-cycle min trace!), designer bypasses `is_full`!
        target_slot = 5 if dual_watermark else 1
        wr_at_wrap = aig.eq_const(wr[:depth_bits], target_slot)
        if dual_watermark:
            bug_bypass = aig.and_all([is_full, wr_at_wrap, push_req, pop_req])
            do_push = aig.or2(aig.and2(push_req, is_full ^ 1), bug_bypass)
            do_pop = aig.and2(pop_req, aig.and2(is_empty ^ 1, bug_bypass ^ 1))
        else:
            bug_bypass = aig.and_all([is_full, wr_at_wrap, push_req, pop_req ^ 1])
            do_push = aig.or2(aig.and2(push_req, is_full ^ 1), bug_bypass)
            do_pop = aig.and2(pop_req, is_empty ^ 1)

        wr_inc, _ = aig.add_word(wr, aig.const_word(1, pw))
        rd_inc, _ = aig.add_word(rd, aig.const_word(1, pw))
        wr = aig.mux_word(do_push, wr_inc, wr)
        rd = aig.mux_word(do_pop, rd_inc, rd)

        occ_p1, _ = aig.add_word(occ, aig.const_word(1, pw))
        occ_m1, _ = aig.sub_word(occ, aig.const_word(1, pw))
        occ_after_push = aig.mux_word(do_push, occ_p1, occ)
        occ = aig.mux_word(do_pop, aig.mux_word(do_push, occ, occ_m1), occ_after_push)

        # Safety property: occupancy must never exceed `cap`!
        overflow = aig.uge_word(occ, aig.const_word(cap + 1, pw))
        bad_events.append(overflow)

    aig.assert_true(aig.or_all(bad_events))
    return aig


def build_fifo_kinduction_safe(depth_bits: int, k: int) -> AigBuilder:
    """k-Induction proof that corrected circular FIFO preserves `occ == (wr - rd) mod 2*cap <= cap`."""
    aig = AigBuilder()
    pw = depth_bits + 1
    cap = 1 << depth_bits
    wr = aig.new_word(pw)
    rd = aig.new_word(pw)
    occ = aig.new_word(pw)

    def inv(w_w: list[int], r_w: list[int], o_w: list[int]) -> int:
        diff, _ = aig.sub_word(w_w, r_w)
        eq_diff = aig.eq_word(o_w, diff)
        le_cap = aig.uge_word(aig.const_word(cap, pw), o_w)
        return aig.and2(eq_diff, le_cap)

    for _ in range(k):
        aig.assert_true(inv(wr, rd, occ))
        push_req = aig.new_input()
        pop_req = aig.new_input()

        lo_eq = aig.eq_word(wr[:depth_bits], rd[:depth_bits])
        msb_diff = aig.xor2(wr[depth_bits], rd[depth_bits])
        is_full = aig.and2(lo_eq, msb_diff)
        is_empty = aig.and2(lo_eq, msb_diff ^ 1)

        do_push = aig.and2(push_req, is_full ^ 1)
        do_pop = aig.and2(pop_req, is_empty ^ 1)

        wr_inc, _ = aig.add_word(wr, aig.const_word(1, pw))
        rd_inc, _ = aig.add_word(rd, aig.const_word(1, pw))
        wr = aig.mux_word(do_push, wr_inc, wr)
        rd = aig.mux_word(do_pop, rd_inc, rd)

        occ_p1, _ = aig.add_word(occ, aig.const_word(1, pw))
        occ_m1, _ = aig.sub_word(occ, aig.const_word(1, pw))
        inc_only = aig.and2(do_push, do_pop ^ 1)
        dec_only = aig.and2(do_pop, do_push ^ 1)
        occ = aig.mux_word(inc_only, occ_p1, aig.mux_word(dec_only, occ_m1, occ))

    aig.assert_true(inv(wr, rd, occ) ^ 1)
    return aig


# ============================================================================
# 3. 8-Master Round-Robin Bus Arbiter k-Induction Safety Proof (UNSAT)
# ============================================================================

def build_arbiter_mutex_kinduction(n_masters: int, k: int) -> AigBuilder:
    """k-Induction proof of mutual exclusion & one-hot token invariant for round-robin arbiter."""
    aig = AigBuilder()
    tok = [aig.new_input() for _ in range(n_masters)]

    def is_onehot(bits: list[int]) -> int:
        at_least_one = aig.or_all(bits)
        amo_pairs: list[int] = []
        for i in range(len(bits)):
            for j in range(i + 1, len(bits)):
                amo_pairs.append(aig.and2(bits[i], bits[j]) ^ 1)
        return aig.and2(at_least_one, aig.and_all(amo_pairs))

    def is_amo(bits: list[int]) -> int:
        amo_pairs: list[int] = []
        for i in range(len(bits)):
            for j in range(i + 1, len(bits)):
                amo_pairs.append(aig.and2(bits[i], bits[j]) ^ 1)
        return aig.and_all(amo_pairs)

    for _ in range(k):
        aig.assert_true(is_onehot(tok))
        req = [aig.new_input() for _ in range(n_masters)]

        # Priority-masked circular grant starting from active token position
        grant = [0] * n_masters
        for i in range(n_masters):
            # Master i wins if req[i] and for some offset d, tok[(i-d)%n] is set and no earlier master requested
            win_terms: list[int] = []
            for d in range(n_masters):
                src = (i - d) % n_masters
                conds = [tok[src], req[i]]
                for step in range(d):
                    mid = (src + step) % n_masters
                    conds.append(req[mid] ^ 1)
                win_terms.append(aig.and_all(conds))
            grant[i] = aig.or_all(win_terms)

        # Advance token to (winner + 1) % n if any grant, else rotate by 1
        any_g = aig.or_all(grant)
        next_tok = [
            aig.mux(any_g, grant[(i - 1) % n_masters], tok[(i - 1) % n_masters])
            for i in range(n_masters)
        ]

        # Mutual exclusion holds at every step too
        aig.assert_true(is_amo(grant))
        tok = next_tok

    # Check violation of token one-hotness OR grant mutual exclusion on final frame
    req_f = [aig.new_input() for _ in range(n_masters)]
    grant_f = [0] * n_masters
    for i in range(n_masters):
        win_terms = []
        for d in range(n_masters):
            src = (i - d) % n_masters
            conds = [tok[src], req_f[i]]
            for step in range(d):
                mid = (src + step) % n_masters
                conds.append(req_f[mid] ^ 1)
            win_terms.append(aig.and_all(conds))
        grant_f[i] = aig.or_all(win_terms)

    safe_final = aig.and2(is_onehot(tok), is_amo(grant_f))
    aig.assert_true(safe_final ^ 1)
    return aig


def main() -> None:
    suite = Path(__file__).resolve().parent.parent
    specs = [
        ("bmc_pipe_alu_bug_k8", "SAT", build_pipe_alu_bmc(8, False)),
        ("bmc_pipe_alu_bug_k12", "SAT", build_pipe_alu_bmc(12, True)),
        ("kind_pipe_alu_safe_k6", "UNSAT", build_pipe_alu_kinduction(6, False)),
        ("kind_pipe_alu_safe_k10", "UNSAT", build_pipe_alu_kinduction(10, True)),
        ("bmc_fifo_overflow_k10", "SAT", build_fifo_bmc_bug(3, 10, False)),
        ("bmc_fifo_overflow_k14", "SAT", build_fifo_bmc_bug(3, 14, True)),
        ("kind_fifo_inv_k8", "UNSAT", build_fifo_kinduction_safe(4, 8)),
        ("kind_arbiter_mutex_k8", "UNSAT", build_arbiter_mutex_kinduction(8, 8)),
    ]
    exp_rows: list[str] = []
    for name, expected, aig in sorted(specs, key=lambda x: x[0]):
        comment = f"benchmark={name}\ncollection=eda-formal-bmc-kinduction\nexpected={expected}\norigin=AIG"
        ni, na, nv, nc = aig.export_all(
            suite / "aig-orig" / f"{name}.aig.xz",
            suite / "cnf-converted" / f"{name}.cnf.xz",
            suite / "xcnf-converted" / f"{name}.xcnf.xz",
            comment,
        )
        exp_rows.append(f"{name}.aig\t{expected}")
        print(f"  {name:28s} {expected:5s}  I={ni:4d}  ANDs={na:6d}  CNF=({nv}v, {nc}c)")
    (suite / "expected.tsv").write_text("\n".join(exp_rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
