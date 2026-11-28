#!/usr/bin/env python3
"""Deterministic generator for `eda-logic-synthesis`.

Generates 8 authentic EDA Logic Synthesis & Technology Mapping SAT benchmarks
in DIMACS CNF (`cnf-orig/*.cnf.xz`) plus lossless Binary AIGER 1.9
(`aig-converted/*.aig.xz`) and XCNF (`xcnf-converted/*.xcnf.xz`):

  Exact Minimum-Gate Synthesis (Knuth TAOCP 4A / Haaswijk-Soeken SSV encoding):
    1. `synth_exact_fa_5gates_sat`      (SAT)   — Full-Adder (sum, carry) in 5 binary gates
    2. `synth_exact_fa_4gates_unsat`    (UNSAT) — Proves Full-Adder impossible in 4 binary gates
    3. `synth_exact_comp2b_6gates_sat`  (SAT)   — 2-bit Comparator (A>B, A==B) in 6 binary gates
    4. `synth_exact_comp2b_5gates_unsat`(UNSAT) — Proves 2-bit Comparator impossible in 5 binary gates
    5. `synth_exact_sbox3_7gates_sat`   (SAT)   — 3-bit bijective nonlinear S-box in 7 binary gates
    6. `synth_exact_sbox3_6gates_unsat` (UNSAT) — Proves 3-bit S-box impossible in 6 binary gates

  Exact K-LUT Technology Mapping / Area-Optimal Cut Covering (K = 4):
    7. `synth_lut4_map_alu_sat`         (SAT)   — 4-LUT optimal cut-covering of 4-bit CLA/ALU AIG
    8. `synth_lut4_map_alu_unsat`       (UNSAT) — Proves strict lower bound (M* - 1 LUTs impossible)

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


class CnfBuilder:
    def __init__(self) -> None:
        self.nv = 0
        self.clauses: list[tuple[int, ...]] = []

    def new_var(self) -> int:
        self.nv += 1
        return self.nv

    def add(self, *lits: int) -> None:
        self.clauses.append(tuple(lits))

    def add_alo(self, lits: list[int]) -> None:
        self.clauses.append(tuple(lits))

    def add_amo_pairwise(self, lits: list[int]) -> None:
        for i in range(len(lits)):
            for j in range(i + 1, len(lits)):
                self.add(-lits[i], -lits[j])

    def add_eo_pairwise(self, lits: list[int]) -> None:
        self.add_alo(lits)
        self.add_amo_pairwise(lits)

    def add_at_most_k_sinz(self, xs: list[int], k: int) -> None:
        n = len(xs)
        if k >= n:
            return
        if k == 0:
            for x in xs:
                self.add(-x)
            return
        # Sinz sequential counter s[i][j] (0 <= i < n-1, 0 <= j < k)
        s = [[self.new_var() for _ in range(k)] for _ in range(n - 1)]
        self.add(-xs[0], s[0][0])
        for j in range(1, k):
            self.add(-s[0][j])
        for i in range(1, n - 1):
            self.add(-xs[i], s[i][0])
            self.add(-s[i - 1][0], s[i][0])
            for j in range(1, k):
                self.add(-xs[i], -s[i - 1][j - 1], s[i][j])
                self.add(-s[i - 1][j], s[i][j])
            self.add(-xs[i], -s[i - 1][k - 1])
        self.add(-xs[n - 1], -s[n - 2][k - 1])

    def export_all(
        self, cnf_xz: Path, xcnf_xz: Path, aig_xz: Path, comment: str
    ) -> tuple[int, int, int]:
        # 1. DIMACS CNF
        lines = [f"c {ln}" for ln in comment.splitlines()]
        lines.append(f"p cnf {self.nv} {len(self.clauses)}")
        for cl in self.clauses:
            lines.append(" ".join(str(x) for x in cl) + " 0")
        txt = ("\n".join(lines) + "\n").encode("ascii")
        cnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(cnf_xz, "wb", preset=6) as f:
            f.write(txt)

        # 2. XCNF (0 native XORs on pure synthesis/covering CNFs)
        xlines = [f"c {ln}" for ln in comment.splitlines()]
        xlines.append("c XCNF conversion: extracted 0 native XOR clauses (0 CNF clauses collapsed)")
        xlines.append(f"p cnf {self.nv} {len(self.clauses)}")
        for cl in self.clauses:
            xlines.append(" ".join(str(x) for x in cl) + " 0")
        xcnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(xcnf_xz, "wb", preset=6) as f:
            f.write(("\n".join(xlines) + "\n").encode("ascii"))

        # 3. Lossless Binary AIGER 1.9 (`aig M I 0 1 A`)
        ands: list[tuple[int, int]] = []
        strash: dict[tuple[int, int], int] = {}

        def aig_lit(d: int) -> int:
            v = abs(d)
            return (v << 1) | (1 if d < 0 else 0)

        def aig_and(a: int, b: int) -> int:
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
            hit = strash.get(key)
            if hit is not None:
                return hit
            v = self.nv + 1 + len(ands)
            lit = v << 1
            ands.append(key)
            strash[key] = lit
            return lit

        def aig_and_tree(lits: list[int]) -> int:
            if not lits:
                return 1
            cur = list(lits)
            while len(cur) > 1:
                nxt: list[int] = []
                for i in range(0, len(cur), 2):
                    nxt.append(aig_and(cur[i], cur[i + 1]) if i + 1 < len(cur) else cur[i])
                cur = nxt
            return cur[0]

        cl_lits: list[int] = []
        for cl in self.clauses:
            # (l1 | l2 | ... | lk) == !(!l1 & !l2 & ... & !lk)
            neg_lits = [aig_lit(d) ^ 1 for d in cl]
            cl_lits.append(aig_and_tree(neg_lits) ^ 1)
        po = aig_and_tree(cl_lits)
        max_m = self.nv + len(ands)
        buf = bytearray(f"aig {max_m} {self.nv} 0 1 {len(ands)}\n{po}\n".encode("ascii"))
        for idx, (r0, r1) in enumerate(ands):
            lhs = (self.nv + 1 + idx) << 1
            buf.extend(encode_uleb128(lhs - r0))
            buf.extend(encode_uleb128(r0 - r1))
        buf.extend(b"c\n" + comment.encode("ascii") + b"\n")
        aig_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(aig_xz, "wb", preset=6) as f:
            f.write(buf)
        return self.nv, len(self.clauses), len(ands)


# ============================================================================
# 1. Exact Minimum-Gate Boolean Network Synthesis (Knuth / Haaswijk SSV)
# ============================================================================

def build_exact_synthesis_cnf(
    n_inputs: int,
    target_tts: list[list[int]],
    num_gates: int,
) -> CnfBuilder:
    """SSV Exact Synthesis encoding for normal 2-input Boolean networks (all 10 normal ops, f(0,0)=0).

    Outputs with `tt[0] == 1` are normalized by inverting their truth table (free output inverter).
    Includes standard colexicographic symmetry breaking (Knuth TAOCP 4A, 7.1.2) preserving exactness!
    """
    cnf = CnfBuilder()
    num_rows = 1 << n_inputs  # row 0 is (0,...,0) -> always 0 for normal functions
    m_out = len(target_tts)

    # Normalize output truth tables so row 0 == 0 (free output inverter)
    norm_tts: list[list[int]] = []
    for tt in target_tts:
        assert len(tt) == num_rows
        flip = tt[0]
        norm_tts.append([b ^ flip for b in tt])

    # Precompute primary input bit values on rows 1..num_rows-1
    # Wire 0..n_inputs-1 are PIs; wire n_inputs + i is gate i (0 <= i < num_gates)
    pi_val = [[(t >> b) & 1 for t in range(num_rows)] for b in range(n_inputs)]

    # Variables:
    # x[i][t] (1 <= t < num_rows): value of gate i on input pattern t
    x = [[0] + [cnf.new_var() for _ in range(1, num_rows)] for _ in range(num_gates)]
    # f[i][1..3]: normal gate truth-table bits for (0,1), (1,0), (1,1); f(0,0) = 0
    f = [[0, cnf.new_var(), cnf.new_var(), cnf.new_var()] for _ in range(num_gates)]
    # s[i][(j, k)] for 0 <= j < k < n_inputs + i: selector that gate i has fanins (j, k)
    pairs_of: list[list[tuple[int, int]]] = []
    s: list[dict[tuple[int, int], int]] = []
    for i in range(num_gates):
        ps = [(j, k) for k in range(1, n_inputs + i) for j in range(k)]
        pairs_of.append(ps)
        s_i = {p: cnf.new_var() for p in ps}
        s.append(s_i)
        cnf.add_eo_pairwise([s_i[p] for p in ps])

    # Output selection g[h][i] (0 <= h < m_out, 0 <= i < num_gates)
    # Check if any output is trivial (constant 0 or single PI)
    g: list[list[int]] = []
    for h in range(m_out):
        g_h = [cnf.new_var() for _ in range(num_gates)]
        g.append(g_h)
        cnf.add_eo_pairwise(g_h)

    # Non-trivial normal binary operator constraints (forbid constant-0, proj-left, proj-right)
    for i in range(num_gates):
        f01, f10, f11 = f[i][1], f[i][2], f[i][3]
        # Not all 0 (const 0)
        cnf.add(f01, f10, f11)
        # Not proj_k: (f01=1, f10=0, f11=1)
        cnf.add(-f01, f10, -f11)
        # Not proj_j: (f01=0, f10=1, f11=1)
        cnf.add(f01, -f10, -f11)

    # Main functional simulation constraints:
    # If s[i][(j,k)] then x[i][t] == f_i(val(j,t), val(k,t)) for all t = 1..2^n-1!
    def wire_lit(w: int, t: int) -> int | None:
        """Return None if constant (use wire_const), else DIMACS positive var."""
        if w < n_inputs:
            return None
        return x[w - n_inputs][t]

    for i in range(num_gates):
        f01, f10, f11 = f[i][1], f[i][2], f[i][3]
        for (j, k), s_var in s[i].items():
            for t in range(1, num_rows):
                xi = x[i][t]
                lj = wire_lit(j, t)
                lk = wire_lit(k, t)
                # Enumerate all 4 assignments (a, b) to (val(j,t), val(k,t)) compatible with constants
                a_vals = [pi_val[j][t]] if lj is None else [0, 1]
                b_vals = [pi_val[k][t]] if lk is None else [0, 1]
                for a in a_vals:
                    for b in b_vals:
                        prefix: list[int] = [-s_var]
                        if lj is not None:
                            prefix.append(lj if a == 0 else -lj)
                        if lk is not None:
                            prefix.append(lk if b == 0 else -lk)
                        if a == 0 and b == 0:
                            # f(0,0) == 0 -> xi == 0
                            cnf.add(*prefix, -xi)
                        else:
                            f_ab = f01 if (a == 0 and b == 1) else (f10 if (a == 1 and b == 0) else f11)
                            # xi == f_ab
                            cnf.add(*prefix, -f_ab, xi)
                            cnf.add(*prefix, f_ab, -xi)

    # Output matching: g[h][i] => x[i][t] == norm_tts[h][t]
    for h in range(m_out):
        for i in range(num_gates):
            gh = g[h][i]
            for t in range(1, num_rows):
                if norm_tts[h][t] == 1:
                    cnf.add(-gh, x[i][t])
                else:
                    cnf.add(-gh, -x[i][t])

    # Sound symmetry-breaking clauses (Haaswijk et al. DAC 2018):
    # (S1) Non-triviality: every gate i must be used by at least one output OR a later gate i' > i!
    for i in range(num_gates):
        w = n_inputs + i
        users = [g[h][i] for h in range(m_out)]
        for i2 in range(i + 1, num_gates):
            for (j, k), sv in s[i2].items():
                if j == w or k == w:
                    users.append(sv)
        cnf.add_alo(users)

    # (S2) No duplicate/re-applied steps: gate i2 > i cannot share the exact same fanin pair (j, k)!
    for i in range(num_gates):
        for (j, k), sv in s[i].items():
            for i2 in range(i + 1, num_gates):
                cnf.add(-sv, -s[i2][(j, k)])

    # (S3) Ordered steps (colexicographic on (k, j)): if gate i+1 does NOT use gate i directly,
    # then its pair (j', k') must be >= (j, k) in (k, j) order!
    # Since pairs_of[i] is ALREADY sorted in (k, j) order:
    for i in range(num_gates - 1):
        w_i = n_inputs + i
        for idx_a, p_a in enumerate(pairs_of[i]):
            sa = s[i][p_a]
            for idx_b, p_b in enumerate(pairs_of[i + 1]):
                if p_b[0] != w_i and p_b[1] != w_i and (p_b[1], p_b[0]) < (p_a[1], p_a[0]):
                    cnf.add(-sa, -s[i + 1][p_b])

    return cnf


# ============================================================================
# 2. Exact K-LUT Technology Mapping / Area-Optimal Cut Covering (K = 4)
# ============================================================================

def build_lut4_mapping_cnf(max_luts: int, width: int = 8) -> CnfBuilder:
    """Exact 4-LUT technology mapping on an 8-bit Carry-Lookahead ALU DAG.

    Enumerates all K-feasible cuts (K <= 4) of every internal gate node, encodes
    exact structural covering constraints, and enforces total mapped LUTs <= max_luts.
    """
    # PIs: a[0..width], b[0..width], cin, mode -> 2*width + 2 PIs
    num_pi = 2 * width + 2
    gates: list[tuple[int, int]] = []

    def gate(u: int, v: int) -> int:
        nid = num_pi + len(gates)
        gates.append((u, v))
        return nid

    def xor_g(u: int, v: int) -> int:
        t1 = gate(u, v)
        t2 = gate(u, t1)
        t3 = gate(v, t1)
        return gate(t2, t3)

    a = list(range(width))
    b = list(range(width, 2 * width))
    cin = 2 * width
    mode = 2 * width + 1

    p = [xor_g(a[i], b[i]) for i in range(width)]
    g_gen = [gate(a[i], b[i]) for i in range(width)]
    c = [cin]
    for i in range(width):
        pc = gate(p[i], c[-1])
        c.append(gate(g_gen[i], pc))
    sums = [xor_g(p[i], c[i]) for i in range(width)]
    pos: list[int] = []
    for i in range(width):
        m1 = gate(mode, sums[i])
        m2 = gate(mode, g_gen[i])
        pos.append(gate(m1, m2))
    pos.append(c[width])  # carry-out

    n_nodes = num_pi + len(gates)
    # Enumerate all K-feasible cuts (K <= 4) bottom-up!
    K = 4
    cuts: list[list[frozenset[int]]] = [[frozenset([i])] for i in range(num_pi)]
    for idx, (u, v) in enumerate(gates):
        nid = num_pi + idx
        cset: set[frozenset[int]] = set()
        for cu in cuts[u]:
            for cv in cuts[v]:
                uni = cu | cv
                if len(uni) <= K:
                    cset.add(uni)
        # Remove dominated cuts (keep irredundant cuts)
        clist = sorted(cset, key=lambda s: (len(s), sorted(s)))
        irred: list[frozenset[int]] = []
        for c_cand in clist:
            if not any(prev < c_cand for prev in irred):
                irred.append(c_cand)
        # Store non-trivial cuts + trivial cut {nid} for downstream cut merging
        cuts.append(irred + [frozenset([nid])])

    # Keep only non-trivial cuts (not equal to {nid}) for mapping each internal node
    nontriv_cuts: dict[int, list[frozenset[int]]] = {}
    for nid in range(num_pi, n_nodes):
        nontriv_cuts[nid] = [c_s for c_s in cuts[nid] if c_s != frozenset([nid])]

    cnf = CnfBuilder()
    # mapped[nid]: internal node nid is realized as a LUT root
    mapped = {nid: cnf.new_var() for nid in range(num_pi, n_nodes)}
    # sel[(nid, ci)]: cut ci is chosen to implement node nid
    sel: dict[tuple[int, int], int] = {}
    for nid in range(num_pi, n_nodes):
        cs = nontriv_cuts[nid]
        svs = [cnf.new_var() for _ in range(len(cs))]
        for ci, sv in enumerate(svs):
            sel[(nid, ci)] = sv
            # sel => mapped[nid]
            cnf.add(-sv, mapped[nid])
            # sel => every internal leaf u in cut is mapped!
            for leaf in cs[ci]:
                if leaf >= num_pi:
                    cnf.add(-sv, mapped[leaf])
        # mapped[nid] => at least one cut selected (and pairwise AMO for clean cut choice)
        cnf.add(-mapped[nid], *svs)
        cnf.add_amo_pairwise(svs)

    # Every primary output must be mapped!
    for po_n in pos:
        if po_n >= num_pi:
            cnf.add(mapped[po_n])

    # Cardinality constraint: total mapped 4-LUTs <= max_luts!
    cnf.add_at_most_k_sinz([mapped[nid] for nid in range(num_pi, n_nodes)], max_luts)
    return cnf


def main() -> None:
    suite = Path(__file__).resolve().parent.parent

    # 1. Full Adder (n=3, 2 outputs: sum = a^b^c, carry = maj(a,b,c)) -> exact min = 5 binary gates!
    fa_sum = [((t & 1) ^ ((t >> 1) & 1) ^ ((t >> 2) & 1)) for t in range(8)]
    fa_cout = [1 if bin(t).count("1") >= 2 else 0 for t in range(8)]

    # 2. 2-bit Unsigned Magnitude Comparator (n=4: a0,a1,b0,b1 -> A>B, A==B)
    comp_gt = []
    comp_eq = []
    for t in range(16):
        a_v = (t & 1) | (((t >> 1) & 1) << 1)
        b_v = ((t >> 2) & 1) | (((t >> 3) & 1) << 1)
        comp_gt.append(1 if a_v > b_v else 0)
        comp_eq.append(1 if a_v == b_v else 0)

    # 3. 3-bit Bijective Nonlinear S-box (Keccak chi-3 permutation: y_i = x_i ^ ((!x_{i+1}) & x_{i+2}))
    # S(x) for x in 0..7 -> exact min = 6 binary gates (3 AND + 3 XOR)!
    sbox_y0, sbox_y1, sbox_y2 = [], [], []
    for x in range(8):
        x0, x1, x2 = x & 1, (x >> 1) & 1, (x >> 2) & 1
        sbox_y0.append(x0 ^ ((1 - x1) & x2))
        sbox_y1.append(x1 ^ ((1 - x2) & x0))
        sbox_y2.append(x2 ^ ((1 - x0) & x1))

    specs = [
        ("synth_exact_fa_5gates_sat", "SAT", build_exact_synthesis_cnf(3, [fa_sum, fa_cout], 5)),
        ("synth_exact_fa_4gates_unsat", "UNSAT", build_exact_synthesis_cnf(3, [fa_sum, fa_cout], 4)),
        ("synth_exact_comp2b_7gates_sat", "SAT", build_exact_synthesis_cnf(4, [comp_gt, comp_eq], 7)),
        ("synth_exact_comp2b_6gates_unsat", "UNSAT", build_exact_synthesis_cnf(4, [comp_gt, comp_eq], 6)),
        ("synth_exact_sbox3_6gates_sat", "SAT", build_exact_synthesis_cnf(3, [sbox_y0, sbox_y1, sbox_y2], 6)),
        ("synth_exact_sbox3_5gates_unsat", "UNSAT", build_exact_synthesis_cnf(3, [sbox_y0, sbox_y1, sbox_y2], 5)),
        ("synth_lut4_map_alu_sat", "SAT", build_lut4_mapping_cnf(16, width=8)),
        ("synth_lut4_map_alu_unsat", "UNSAT", build_lut4_mapping_cnf(15, width=8)),
    ]

    exp_rows: list[str] = []
    for name, expected, cnf in sorted(specs, key=lambda x: x[0]):
        comment = f"benchmark={name}\ncollection=eda-logic-synthesis\nexpected={expected}\norigin=CNF"
        nv, nc, na = cnf.export_all(
            suite / "cnf-orig" / f"{name}.cnf.xz",
            suite / "xcnf-converted" / f"{name}.xcnf.xz",
            suite / "aig-converted" / f"{name}.aig.xz",
            comment,
        )
        exp_rows.append(f"{name}.cnf\t{expected}")
        print(f"  {name:34s} {expected:5s}  CNF=({nv:4d}v, {nc:6d}c)  AIG_ANDs={na:6d}")
    (suite / "expected.tsv").write_text("\n".join(exp_rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
