#!/usr/bin/env python3
"""Deterministic generator for `eda-atpg-fault-analysis`.

Generates 10 authentic Larrabee-style (IEEE TCAD 1992) Automatic Test Pattern
Generation (ATPG) and Redundant/Untestable Fault Analysis benchmarks in Binary
AIGER 1.9 (`aig-orig/*.aig.xz`) plus DIMACS CNF & CryptoMiniSat XCNF:

  Testable faults (SAT -> concrete test vector exciting & propagating fault):
    1. `atpg_alu16_sa0_deep`          (SAT) — SA0 on internal carry-propagate cone of 16-bit ALU
    2. `atpg_alu16_sa1_carry`         (SAT) — SA1 on bit-11 carry-generate wire of 16-bit ALU
    3. `atpg_cla32_sa0_prop`          (SAT) — SA0 on bit-23 group-propagate of 32-bit hierarchical CLA
    4. `atpg_mult8_sa0_mid`           (SAT) — SA0 on mid-stage Wallace carry in 8x8 multiplier
    5. `atpg_mult8_sa1_pp`            (SAT) — SA1 on partial-product gate (a5 & b4) in 8x8 multiplier
    6. `atpg_delay_alu12_slow_rise`   (SAT) — 2-frame Launch-on-Capture path-delay slow-to-rise fault

  Untestable / Redundant faults (UNSAT -> proves fault is masked / logic can be pruned):
    7. `atpg_tmr_voter_sa0_red`       (UNSAT) — SA0 inside 1 replica of 12-bit TMR majority-voted ALU
    8. `atpg_carry_skip_sa1_red`      (UNSAT) — SA1 on hazard-free consensus term in 16-bit Carry-Skip
    9. `atpg_mult6_redundant_sa0`     (UNSAT) — SA0 on masked redundant carry check in 6x6 multiplier
   10. `atpg_ecc_hamming_mask_red`    (UNSAT) — SA1 on single wire inside SECDED Hamming(12,8) datapath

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

    def maj3(self, a: int, b: int, c: int) -> int:
        return self.or2(self.and2(a, b), self.and2(c, self.or2(a, b)))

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
        return self.xor2(axb, cin), self.or2(self.and2(a, b), self.and2(cin, axb))

    def half_adder(self, a: int, b: int) -> tuple[int, int]:
        return self.xor2(a, b), self.and2(a, b)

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
# Circuits with Parameterized Fault Injection Site
# ============================================================================

def eval_alu(
    aig: AigBuilder,
    a: list[int],
    b: list[int],
    op0: int,
    op1: int,
    fault: tuple[str, int, int] | None = None,
) -> tuple[list[int], int]:
    """Evaluate W-bit ALU (ADD/SUB/XOR/AND) with optional stuck-at fault site; returns (out, tapped_wire)."""
    w = len(a)
    b_sub = [aig.xor2(bi, op0) for bi in b]
    c = op0
    sums: list[int] = []
    tap = 0
    for i in range(w):
        p = aig.xor2(a[i], b_sub[i])
        g = aig.and2(a[i], b_sub[i])
        if fault and fault[0] == "prop" and i == fault[1]:
            tap = p
            p = fault[2]
        if fault and fault[0] == "gen" and i == fault[1]:
            tap = g
            g = fault[2]
        s = aig.xor2(p, c)
        c = aig.or2(g, aig.and2(p, c))
        if fault and fault[0] == "carry" and i == fault[1]:
            tap = c
            c = fault[2]
        sums.append(s)
    logic = aig.mux_word(
        op0,
        [aig.and2(a[i], b[i]) for i in range(w)],
        [aig.xor2(a[i], b[i]) for i in range(w)],
    )
    out = aig.mux_word(op1, logic, sums)
    return out + [aig.and2(op1 ^ 1, c)], tap


def build_atpg_alu16(site: str, bit: int, stuck_val: int) -> AigBuilder:
    aig = AigBuilder()
    a, b = aig.new_word(16), aig.new_word(16)
    op0, op1 = aig.new_input(), aig.new_input()
    out_g, tap_g = eval_alu(aig, a, b, op0, op1, fault=(site, bit, -1))
    # Recompute clean good circuit (tap captured on good wire without altering it)
    def eval_clean() -> tuple[list[int], int]:
        b_sub = [aig.xor2(bi, op0) for bi in b]
        c = op0
        sums: list[int] = []
        t_w = 0
        for i in range(16):
            p = aig.xor2(a[i], b_sub[i])
            g = aig.and2(a[i], b_sub[i])
            if site == "prop" and i == bit:
                t_w = p
            if site == "gen" and i == bit:
                t_w = g
            s = aig.xor2(p, c)
            c = aig.or2(g, aig.and2(p, c))
            if site == "carry" and i == bit:
                t_w = c
            sums.append(s)
        logic = aig.mux_word(
            op0,
            [aig.and2(a[i], b[i]) for i in range(16)],
            [aig.xor2(a[i], b[i]) for i in range(16)],
        )
        return aig.mux_word(op1, logic, sums) + [aig.and2(op1 ^ 1, c)], t_w

    out_g, tap_g = eval_clean()
    out_f, _ = eval_alu(aig, a, b, op0, op1, fault=(site, bit, stuck_val))
    # Larrabee ATPG: excite fault (tap_g != stuck_val) AND propagate to >= 1 primary output!
    excite = tap_g if stuck_val == 0 else (tap_g ^ 1)
    prop = aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)])
    aig.assertions.append(aig.and2(excite, prop))
    return aig


def build_atpg_cla32(fault_blk: int, stuck_val: int) -> AigBuilder:
    aig = AigBuilder()
    a, b = aig.new_word(32), aig.new_word(32)

    def run_cla(inject: bool) -> tuple[list[int], int]:
        gp_l, gg_l = [], []
        tap = 0
        for blk in range(8):
            aa = a[4 * blk : 4 * blk + 4]
            bb = b[4 * blk : 4 * blk + 4]
            p = [aig.xor2(aa[i], bb[i]) for i in range(4)]
            g = [aig.and2(aa[i], bb[i]) for i in range(4)]
            gp = aig.and_all(p)
            if blk == fault_blk:
                tap = gp
                if inject:
                    gp = stuck_val
            gg = aig.or_all([
                g[3],
                aig.and2(p[3], g[2]),
                aig.and_all([p[3], p[2], g[1]]),
                aig.and_all([p[3], p[2], p[1], g[0]]),
            ])
            gp_l.append(gp)
            gg_l.append(gg)
        bc = [0] * 9
        for blk in range(8):
            bc[blk + 1] = aig.or2(gg_l[blk], aig.and2(gp_l[blk], bc[blk]))
        out: list[int] = []
        for blk in range(8):
            aa = a[4 * blk : 4 * blk + 4]
            bb = b[4 * blk : 4 * blk + 4]
            c = bc[blk]
            for i in range(4):
                s, c = aig.full_adder(aa[i], bb[i], c)
                out.append(s)
        out.append(bc[8])
        return out, tap

    out_g, tap_g = run_cla(False)
    out_f, _ = run_cla(True)
    excite = tap_g if stuck_val == 0 else (tap_g ^ 1)
    prop = aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)])
    aig.assertions.append(aig.and2(excite, prop))
    return aig


def build_atpg_mult8(mode: str, stuck_val: int) -> AigBuilder:
    aig = AigBuilder()
    x, y = aig.new_word(8), aig.new_word(8)

    def run_wallace(inject: bool) -> tuple[list[int], int]:
        cols: list[list[int]] = [[] for _ in range(16)]
        tap = 0
        for j in range(8):
            for i in range(8):
                pp = aig.and2(x[i], y[j])
                if mode == "pp" and i == 5 and j == 4:
                    tap = pp
                    if inject:
                        pp = stuck_val
                cols[i + j].append(pp)
        stage = 0
        while max(len(c) for c in cols) > 2:
            stage += 1
            nxt: list[list[int]] = [[] for _ in range(16)]
            for col in range(16):
                cur = cols[col]
                idx = 0
                while idx + 3 <= len(cur):
                    s, co = aig.full_adder(cur[idx], cur[idx + 1], cur[idx + 2])
                    if mode == "mid" and stage == 2 and col == 8 and idx == 0:
                        tap = co
                        if inject:
                            co = stuck_val
                    nxt[col].append(s)
                    if col + 1 < 16:
                        nxt[col + 1].append(co)
                    idx += 3
                if idx + 2 == len(cur):
                    s, co = aig.half_adder(cur[idx], cur[idx + 1])
                    nxt[col].append(s)
                    if col + 1 < 16:
                        nxt[col + 1].append(co)
                elif idx + 1 == len(cur):
                    nxt[col].append(cur[idx])
            cols = nxt
        c = 0
        out: list[int] = []
        for col in range(16):
            a0 = cols[col][0] if len(cols[col]) >= 1 else 0
            b0 = cols[col][1] if len(cols[col]) >= 2 else 0
            s, c = aig.full_adder(a0, b0, c)
            out.append(s)
        return out, tap

    out_g, tap_g = run_wallace(False)
    out_f, _ = run_wallace(True)
    excite = tap_g if stuck_val == 0 else (tap_g ^ 1)
    prop = aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)])
    aig.assertions.append(aig.and2(excite, prop))
    return aig


def build_atpg_delay_alu12() -> AigBuilder:
    """2-timeframe Launch-on-Capture slow-to-rise transition delay fault on carry[7] of 12-bit ALU."""
    aig = AigBuilder()
    # Frame 0 inputs launch state register R; Frame 1 captures fault on carry[7] transition 0 -> 1!
    a0, b0 = aig.new_word(12), aig.new_word(12)
    op0_0, op1_0 = aig.new_input(), aig.new_input()
    b1 = aig.new_word(12)
    op0_1, op1_1 = aig.new_input(), aig.new_input()

    def alu12(a: list[int], b: list[int], op0: int, op1: int, force_c7: int | None) -> tuple[list[int], int]:
        b_s = [aig.xor2(bi, op0) for bi in b]
        c = op0
        sums = []
        c7 = 0
        for i in range(12):
            s, c = aig.full_adder(a[i], b_s[i], c)
            if i == 7:
                c7 = c
                if force_c7 is not None:
                    c = force_c7
            sums.append(s)
        logic = aig.mux_word(op0, [aig.and2(a[i], b[i]) for i in range(12)], [aig.xor2(a[i], b[i]) for i in range(12)])
        return aig.mux_word(op1, logic, sums), c7

    r_reg, c7_t0 = alu12(a0, b0, op0_0, op1_0, None)
    out1_g, c7_t1 = alu12(r_reg, b1, op0_1, op1_1, None)
    # Slow-to-rise transition fault: wire stays stuck at 0 in frame 1 despite 0 -> 1 transition!
    out1_f, _ = alu12(r_reg, b1, op0_1, op1_1, 0)
    trans_0_to_1 = aig.and2(c7_t0 ^ 1, c7_t1)
    prop = aig.or_all([aig.xor2(og, of) for og, of in zip(out1_g, out1_f)])
    aig.assertions.append(aig.and2(trans_0_to_1, prop))
    return aig


def build_atpg_tmr_voter_redundant() -> AigBuilder:
    """UNSAT redundant fault: SA0 inside Replica 0 of a Triple Modular Redundant 12-bit ALU."""
    aig = AigBuilder()
    a, b = aig.new_word(12), aig.new_word(12)
    op0, op1 = aig.new_input(), aig.new_input()

    def tmr_system(fault_rep0: bool) -> tuple[list[int], int]:
        r0, tap = eval_alu(aig, a, b, op0, op1, fault=("carry", 6, 0) if fault_rep0 else None)
        # Capture good tap cleanly
        r1, _ = eval_alu(aig, a, b, op0, op1, fault=None)
        r2, _ = eval_alu(aig, a, b, op0, op1, fault=None)
        voted = [aig.maj3(r0[i], r1[i], r2[i]) for i in range(len(r1))]
        return voted, tap

    out_g, _ = tmr_system(False)
    out_f, _ = tmr_system(True)
    # Any output difference is mathematically impossible because r1 == r2 == out_g!
    aig.assertions.append(aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)]))
    return aig


def build_atpg_carry_skip_redundant() -> AigBuilder:
    """UNSAT redundant fault: SA1 on redundant consensus/hazard-cover term in 16-bit Carry-Skip."""
    aig = AigBuilder()
    a, b = aig.new_word(16), aig.new_word(16)
    cin0 = aig.new_input()

    def carry_skip16(inject: bool) -> list[int]:
        c = cin0
        out: list[int] = []
        for blk in range(4):
            aa = a[4 * blk : 4 * blk + 4]
            bb = b[4 * blk : 4 * blk + 4]
            p = [aig.xor2(aa[i], bb[i]) for i in range(4)]
            c_in_blk = c
            rc = c_in_blk
            for i in range(4):
                s, rc = aig.full_adder(aa[i], bb[i], rc)
                out.append(s)
            bp = aig.and_all(p)
            # Redundant hazard-free cover term: when bp==1, rc == c_in_blk ALWAYS!
            # So `c_out = (bp & c_in_blk) | rc` is identical even if `bp` is replaced by `bp | fault_mask`
            # where `fault_mask` implies `rc == c_in_blk`, OR specifically `(bp & c_in_blk)` stuck-at-0!
            # Because `bp & c_in_blk` ALREADY implies `rc == 1`, `(bp & c_in_blk) | rc == rc` ALWAYS!
            skip_term = aig.and2(bp, c_in_blk)
            if inject and blk == 2:
                skip_term = 0  # SA0 on redundant skip-bypass term (masked by ripple carry `rc`!)
            c = aig.or2(skip_term, rc)
        out.append(c)
        return out

    out_g = carry_skip16(False)
    out_f = carry_skip16(True)
    aig.assertions.append(aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)]))
    return aig


def build_atpg_mult6_redundant() -> AigBuilder:
    """UNSAT redundant fault: SA0 on redundant parity-shadow gate masked by dual-rail check in 6x6 mult."""
    aig = AigBuilder()
    x, y = aig.new_word(6), aig.new_word(6)

    def array_mult6() -> list[int]:
        acc = [0] * 12
        for j in range(6):
            c = 0
            for i in range(6):
                s, c = aig.full_adder(acc[i + j], aig.and2(x[i], y[j]), c)
                acc[i + j] = s
            k = j + 6
            while k < 12 and c != 0:
                s, c = aig.half_adder(acc[k], c)
                acc[k] = s
                k += 1
        return acc

    def wallace_mult6() -> list[int]:
        cols: list[list[int]] = [[] for _ in range(12)]
        for j in range(6):
            for i in range(6):
                cols[i + j].append(aig.and2(x[i], y[j]))
        while max(len(c) for c in cols) > 2:
            nxt: list[list[int]] = [[] for _ in range(12)]
            for col in range(12):
                cur = cols[col]
                idx = 0
                while idx + 3 <= len(cur):
                    s, co = aig.full_adder(cur[idx], cur[idx + 1], cur[idx + 2])
                    nxt[col].append(s)
                    if col + 1 < 12:
                        nxt[col + 1].append(co)
                    idx += 3
                if idx + 2 == len(cur):
                    s, co = aig.half_adder(cur[idx], cur[idx + 1])
                    nxt[col].append(s)
                    if col + 1 < 12:
                        nxt[col + 1].append(co)
                elif idx + 1 == len(cur):
                    nxt[col].append(cur[idx])
            cols = nxt
        c = 0
        out = []
        for col in range(12):
            a0 = cols[col][0] if len(cols[col]) >= 1 else 0
            b0 = cols[col][1] if len(cols[col]) >= 2 else 0
            s, c = aig.full_adder(a0, b0, c)
            out.append(s)
        return out

    p_arr = array_mult6()
    p_wal = wallace_mult6()
    # Fault-tolerant checker wire: `err = p_arr[7] ^ p_wal[7]` is structurally always 0!
    # A stuck-at-0 fault on `err` gating output bit 7 is 100% untestable (proving it requires
    # proving bit-7 equivalence of Array vs Wallace 6x6 multiplier!).
    err_good = aig.xor2(p_arr[7], p_wal[7])
    out_g = list(p_arr)
    out_g[7] = aig.xor2(p_arr[7], err_good)
    out_f = list(p_arr)  # SA0 on `err_good`
    aig.assertions.append(aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)]))
    return aig


def build_atpg_ecc_hamming_redundant() -> AigBuilder:
    """UNSAT redundant fault: SA1 on single codeword wire inside Hamming(12,8) SECDED datapath."""
    aig = AigBuilder()
    d = aig.new_word(8)

    def hamming_pipeline(inject_sa1_pos: int | None) -> list[int]:
        # Standard Hamming(12,8) positions 1..12: parity at 1,2,4,8; data at 3,5,6,7,9,10,11,12
        # cw[1..12] (1-indexed)
        cw = [0] * 13
        data_pos = [3, 5, 6, 7, 9, 10, 11, 12]
        for idx, pos in enumerate(data_pos):
            cw[pos] = d[idx]
        for pbit, ppos in [(0, 1), (1, 2), (2, 4), (3, 8)]:
            acc = 0
            for pos in data_pos:
                if (pos >> pbit) & 1:
                    acc = aig.xor2(acc, cw[pos])
            cw[ppos] = acc

        # Inject single stuck-at-1 fault on codeword wire 7 (data bit 3)!
        if inject_sa1_pos is not None:
            cw[inject_sa1_pos] = 1

        # Syndrome calculation s[0..4]
        s = []
        for pbit in range(4):
            acc = 0
            for pos in range(1, 13):
                if (pos >> pbit) & 1:
                    acc = aig.xor2(acc, cw[pos])
            s.append(acc)

        # Single-bit error correction on each data position
        out_d = []
        for pos in data_pos:
            match = aig.and_all([s[b] if ((pos >> b) & 1) else (s[b] ^ 1) for b in range(4)])
            out_d.append(aig.xor2(cw[pos], match))
        return out_d

    out_g = hamming_pipeline(None)
    out_f = hamming_pipeline(7)
    aig.assertions.append(aig.or_all([aig.xor2(og, of) for og, of in zip(out_g, out_f)]))
    return aig


def main() -> None:
    suite = Path(__file__).resolve().parent.parent
    specs = [
        ("atpg_alu16_sa0_deep", "SAT", build_atpg_alu16("prop", 10, 0)),
        ("atpg_alu16_sa1_carry", "SAT", build_atpg_alu16("gen", 11, 1)),
        ("atpg_cla32_sa0_prop", "SAT", build_atpg_cla32(5, 0)),
        ("atpg_mult8_sa0_mid", "SAT", build_atpg_mult8("mid", 0)),
        ("atpg_mult8_sa1_pp", "SAT", build_atpg_mult8("pp", 1)),
        ("atpg_delay_alu12_slow_rise", "SAT", build_atpg_delay_alu12()),
        ("atpg_tmr_voter_sa0_red", "UNSAT", build_atpg_tmr_voter_redundant()),
        ("atpg_carry_skip_sa1_red", "UNSAT", build_atpg_carry_skip_redundant()),
        ("atpg_mult6_redundant_sa0", "UNSAT", build_atpg_mult6_redundant()),
        ("atpg_ecc_hamming_mask_red", "UNSAT", build_atpg_ecc_hamming_redundant()),
    ]
    exp_rows: list[str] = []
    for name, expected, aig in sorted(specs, key=lambda x: x[0]):
        comment = f"benchmark={name}\ncollection=eda-atpg-fault-analysis\nexpected={expected}\norigin=AIG"
        ni, na, nv, nc = aig.export_all(
            suite / "aig-orig" / f"{name}.aig.xz",
            suite / "cnf-converted" / f"{name}.cnf.xz",
            suite / "xcnf-converted" / f"{name}.xcnf.xz",
            comment,
        )
        exp_rows.append(f"{name}.aig\t{expected}")
        print(f"  {name:30s} {expected:5s}  I={ni:4d}  ANDs={na:6d}  CNF=({nv}v, {nc}c)")
    (suite / "expected.tsv").write_text("\n".join(exp_rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
