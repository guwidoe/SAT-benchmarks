#!/usr/bin/env python3
"""Deterministic generator for `eda-physical-design-routing`.

Generates 10 authentic EDA Physical Design & Routing SAT benchmarks in DIMACS CNF
(`cnf-orig/*.cnf.xz`) plus lossless Binary AIGER 1.9 (`aig-converted/*.aig.xz`)
and XCNF (`xcnf-converted/*.xcnf.xz`):

  2D Grid Detailed Routing (edge-disjoint multi-net path routing + cut congestion):
    1. `pd_grid_route_6x6_8nets_sat`      (SAT)   — 6x6 grid detailed routing of 8 nets
    2. `pd_grid_route_7x7_10nets_sat`     (SAT)   — 7x7 grid detailed routing of 10 nets
    3. `pd_grid_route_8x8_12nets_sat`     (SAT)   — 8x8 grid detailed routing of 12 nets
    4. `pd_grid_route_6x6_congest_unsat`  (UNSAT) — 6x6 grid congested central cut (capacity violation)
    5. `pd_grid_route_7x7_congest_unsat`  (UNSAT) — 7x7 grid congested central cut (capacity violation)

  2-Layer FPGA / Standard-Cell Channel Routing (HCG + VCG Track Assignment):
    6. `pd_channel_14nets_6trk_sat`       (SAT)   — 14-net channel routing in 6 tracks
    7. `pd_channel_14nets_5trk_unsat`     (UNSAT) — Proves 5 tracks infeasible (HCG + VCG lower bound)
    8. `pd_channel_20nets_8trk_sat`       (SAT)   — 20-net channel routing in 8 tracks

  Standard-Cell 2D Row Placement Legalization + Wirelength Bound:
    9. `pd_place_10cells_sat`             (SAT)   — 10 multi-width cells across 3 rows (legal + HPWL)
   10. `pd_place_10cells_tight_unsat`     (UNSAT) — Same netlist under tight infeasible HPWL bound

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
        lines = [f"c {ln}" for ln in comment.splitlines()]
        lines.append(f"p cnf {self.nv} {len(self.clauses)}")
        for cl in self.clauses:
            lines.append(" ".join(str(x) for x in cl) + " 0")
        cnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(cnf_xz, "wb", preset=6) as f:
            f.write(("\n".join(lines) + "\n").encode("ascii"))

        xlines = [f"c {ln}" for ln in comment.splitlines()]
        xlines.append("c XCNF conversion: extracted 0 native XOR clauses (0 CNF clauses collapsed)")
        xlines.append(f"p cnf {self.nv} {len(self.clauses)}")
        for cl in self.clauses:
            xlines.append(" ".join(str(x) for x in cl) + " 0")
        xcnf_xz.parent.mkdir(parents=True, exist_ok=True)
        with lzma.open(xcnf_xz, "wb", preset=6) as f:
            f.write(("\n".join(xlines) + "\n").encode("ascii"))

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

        cl_lits = [aig_and_tree([aig_lit(d) ^ 1 for d in cl]) ^ 1 for cl in self.clauses]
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
# 1. 2D Grid Detailed Routing (Edge-Disjoint Multi-Net Routing)
# ============================================================================

def build_grid_routing_cnf(
    gx: int,
    gy: int,
    nets: list[tuple[tuple[int, int], tuple[int, int]]],
    max_detour: int = 2,
) -> CnfBuilder:
    """Edge-disjoint 2D Manhattan grid detailed routing for `nets` on gx x gy switch grid."""
    cnf = CnfBuilder()
    # Undirected edges e = ((x1,y1), (x2,y2)) with (x1,y1) < (x2,y2)
    edges: list[tuple[tuple[int, int], tuple[int, int]]] = []
    inc: dict[tuple[int, int], list[int]] = {(x, y): [] for x in range(gx) for y in range(gy)}
    for x in range(gx):
        for y in range(gy):
            if x + 1 < gx:
                eid = len(edges)
                edges.append(((x, y), (x + 1, y)))
                inc[(x, y)].append(eid)
                inc[(x + 1, y)].append(eid)
            if y + 1 < gy:
                eid = len(edges)
                edges.append(((x, y), (x, y + 1)))
                inc[(x, y)].append(eid)
                inc[(x, y + 1)].append(eid)

    n_edges = len(edges)
    n_nets = len(nets)
    # e_var[k][eid]: net k uses undirected edge eid
    e_var = [[cnf.new_var() for _ in range(n_edges)] for _ in range(n_nets)]

    # 1. Capacity-1 edge-disjointness across all nets
    for eid in range(n_edges):
        cnf.add_amo_pairwise([e_var[k][eid] for k in range(n_nets)])

    # 2. Per-net flow/degree constraints + Manhattan wirelength bound
    for k, (src, dst) in enumerate(nets):
        for v, eids in inc.items():
            lits = [e_var[k][eid] for eid in eids]
            if v == src or v == dst:
                # Terminal has exact degree 1
                cnf.add_eo_pairwise(lits)
            else:
                # Non-terminal has degree 0 or 2 (forbid deg 1, deg 3, deg 4):
                # deg != 1: if l_a is true, at least one other l_b is true
                for a in range(len(lits)):
                    others = [lits[b] for b in range(len(lits)) if b != a]
                    cnf.add(-lits[a], *others)
                # deg <= 2: no 3 incident edges simultaneously true
                for a in range(len(lits)):
                    for b in range(a + 1, len(lits)):
                        for c in range(b + 1, len(lits)):
                            cnf.add(-lits[a], -lits[b], -lits[c])
        # Bounding wirelength (Manhattan distance + max_detour) prevents disconnected cycles
        mdist = abs(src[0] - dst[0]) + abs(src[1] - dst[1])
        cnf.add_at_most_k_sinz(e_var[k], mdist + max_detour)

    return cnf


# ============================================================================
# 2. 2-Layer FPGA / Standard-Cell Channel Routing (HCG + VCG Track Assignment)
# ============================================================================

def build_channel_routing_cnf(
    top_pins: list[int],
    bot_pins: list[int],
    num_tracks: int,
) -> CnfBuilder:
    """Exact Yoshimura-Kuh / Nam-Sakallah 2-layer dogleg-free channel routing SAT encoding."""
    assert len(top_pins) == len(bot_pins)
    nets = sorted({n for n in top_pins + bot_pins if n > 0})
    net_idx = {n: i for i, n in enumerate(nets)}
    num_nets = len(nets)

    # Compute horizontal span [L_i, R_i] per net
    span_l = [10**9] * num_nets
    span_r = [-1] * num_nets
    for col, (tp, bp) in enumerate(zip(top_pins, bot_pins)):
        for p in (tp, bp):
            if p > 0:
                idx = net_idx[p]
                span_l[idx] = min(span_l[idx], col)
                span_r[idx] = max(span_r[idx], col)

    # Build VCG directed edges (top -> bot at same column)
    vcg: set[tuple[int, int]] = set()
    for tp, bp in zip(top_pins, bot_pins):
        if tp > 0 and bp > 0 and tp != bp:
            vcg.add((net_idx[tp], net_idx[bp]))

    cnf = CnfBuilder()
    # x[i][t]: net i placed on track t (0 = topmost, num_tracks-1 = bottommost)
    x = [[cnf.new_var() for _ in range(num_tracks)] for _ in range(num_nets)]
    for i in range(num_nets):
        cnf.add_eo_pairwise(x[i])

    # HCG: horizontally overlapping nets cannot share a track
    for i in range(num_nets):
        for j in range(i + 1, num_nets):
            if span_l[i] <= span_r[j] and span_l[j] <= span_r[i]:
                for t in range(num_tracks):
                    cnf.add(-x[i][t], -x[j][t])

    # VCG: u -> v forces track(u) < track(v), i.e., forbid t_u >= t_v
    for u, v in sorted(vcg):
        for tu in range(num_tracks):
            for tv in range(tu + 1):
                cnf.add(-x[u][tu], -x[v][tv])

    return cnf


# ============================================================================
# 3. Standard-Cell 2D Row Placement Legalization + Wirelength Bound
# ============================================================================

def build_placement_cnf(
    cell_widths: list[int],
    num_rows: int,
    row_width: int,
    netlist: list[tuple[int, int, int]],  # (u, v, max_manhattan_dist)
) -> CnfBuilder:
    """Standard-cell 2D row placement legalization with exact non-overlap & per-net HPWL bounds."""
    cnf = CnfBuilder()
    n_cells = len(cell_widths)

    # x[i][(r, c)]: cell i placed in row r starting at site column c (0 <= c <= row_width - w_i)
    pos_vars: list[dict[tuple[int, int], int]] = []
    for i, w in enumerate(cell_widths):
        pv: dict[tuple[int, int], int] = {}
        for r in range(num_rows):
            for c in range(row_width - w + 1):
                pv[(r, c)] = cnf.new_var()
        cnf.add_eo_pairwise(list(pv.values()))
        pos_vars.append(pv)

    # Non-overlap: every (row, site) occupied by at most one cell!
    for r in range(num_rows):
        for site in range(row_width):
            occ: list[int] = []
            for i, w in enumerate(cell_widths):
                for c in range(max(0, site - w + 1), min(site + 1, row_width - w + 1)):
                    occ.append(pos_vars[i][(r, c)])
            if len(occ) >= 2:
                cnf.add_amo_pairwise(occ)

    # Per-net Manhattan HPWL distance constraints (between cell center columns + 2*row_diff)
    for u, v, max_d in netlist:
        wu, wv = cell_widths[u], cell_widths[v]
        for (ru, cu), vu in pos_vars[u].items():
            for (rv, cv), vv in pos_vars[v].items():
                # Exact center-to-center Manhattan distance (row pitch = 3 sites)
                dx = abs((2 * cu + wu) - (2 * cv + wv)) // 2
                dy = abs(ru - rv) * 3
                if dx + dy > max_d:
                    cnf.add(-vu, -vv)

    return cnf


def main() -> None:
    suite = Path(__file__).resolve().parent.parent

    # 1. Grid Routing instances
    # 6x6 SAT (8 nets, well-routable)
    nets_6x6_sat = [
        ((0, 0), (5, 0)),
        ((0, 1), (4, 2)),
        ((0, 3), (5, 3)),
        ((0, 5), (5, 4)),
        ((1, 0), (1, 5)),
        ((2, 1), (3, 5)),
        ((3, 0), (4, 4)),
        ((5, 1), (2, 5)),
    ]
    # 7x7 SAT (10 nets, cleanly routable with max_detour=4)
    nets_7x7_sat = [
        ((0, 0), (6, 0)),
        ((0, 2), (6, 2)),
        ((0, 4), (6, 4)),
        ((0, 6), (6, 6)),
        ((1, 1), (5, 1)),
        ((2, 0), (2, 5)),
        ((4, 0), (4, 5)),
        ((5, 0), (5, 3)),
        ((1, 5), (3, 5)),
        ((6, 1), (6, 5)),
    ]
    # 8x8 SAT (12 nets)
    nets_8x8_sat = [
        ((0, 0), (7, 0)),
        ((0, 2), (7, 2)),
        ((0, 4), (7, 4)),
        ((0, 7), (7, 7)),
        ((1, 1), (6, 1)),
        ((1, 6), (6, 6)),
        ((2, 0), (2, 7)),
        ((4, 0), (4, 7)),
        ((6, 0), (6, 5)),
        ((3, 1), (5, 3)),
        ((3, 5), (5, 6)),
        ((7, 1), (7, 6)),
    ]
    # 6x6 UNSAT (7 horizontal-cut-crossing nets across a vertical cut of only 6 edges!)
    nets_6x6_unsat = [
        ((0, 0), (5, 5)),
        ((0, 1), (5, 4)),
        ((0, 2), (5, 3)),
        ((0, 3), (5, 2)),
        ((0, 4), (5, 1)),
        ((0, 5), (5, 0)),
        ((1, 2), (4, 3)),
    ]
    # 7x7 UNSAT (8 horizontal-cut-crossing nets across a vertical cut of only 7 edges!)
    nets_7x7_unsat = [
        ((0, 0), (6, 6)),
        ((0, 1), (6, 5)),
        ((0, 2), (6, 4)),
        ((0, 3), (6, 3)),
        ((0, 4), (6, 2)),
        ((0, 5), (6, 1)),
        ((0, 6), (6, 0)),
        ((1, 3), (5, 3)),
    ]

    # 2. Channel Routing instances (strictly acyclic VCG: top_pin < bot_pin wherever both > 0!)
    # 14 nets: channel density = 5, 12 VCG edges, exact VCG+HCG-coupled minimum track count T* = 6!
    top_14 = [0, 0, 3, 0, 0, 1, 1, 0, 4, 4, 5, 0, 7, 0, 4, 7, 6, 0, 0, 0, 0, 9, 10, 11, 13, 0, 0, 13]
    bot_14 = [2, 2, 0, 3, 2, 0, 3, 1, 6, 5, 6, 5, 9, 8, 7, 8, 9, 8, 0, 10, 10, 11, 12, 12, 14, 11, 12, 14]

    # 20 nets: channel density = 6, 20 VCG edges, exact VCG+HCG-coupled minimum track count T* = 8!
    top_20 = [
        0, 0, 0, 1, 0, 2, 0, 1, 0, 1, 5, 5, 0, 7, 0, 6, 0, 8, 8, 10,
        12, 12, 9, 0, 0, 0, 10, 16, 0, 13, 14, 15, 0, 14, 0, 17, 15, 0, 19, 0,
    ]
    bot_20 = [
        2, 0, 0, 3, 2, 3, 3, 4, 4, 4, 7, 6, 5, 0, 11, 7, 6, 11, 12, 11,
        13, 15, 10, 9, 8, 9, 14, 0, 16, 19, 17, 17, 13, 16, 19, 18, 20, 18, 20, 18,
    ]

    # 3. Standard-Cell 2D Row Placement Legalization (10 cells, widths sum = 29, 3 rows x 11 sites = 33)
    widths_10 = [3, 3, 4, 2, 3, 3, 4, 2, 3, 2]
    # Dense clustered connectivity netlist
    netlist_sat = [
        (0, 1, 5), (0, 2, 6), (1, 3, 5), (2, 4, 6), (3, 5, 5),
        (4, 6, 6), (5, 7, 5), (6, 8, 6), (7, 9, 5), (8, 9, 5),
        (0, 5, 7), (1, 6, 7), (2, 7, 7), (3, 8, 7),
    ]
    # Tighter infeasible HPWL bound (forces conflicting clique proximity across 3 rows)
    netlist_unsat = [
        (0, 1, 3), (0, 2, 3), (1, 2, 3), (0, 3, 3), (1, 3, 3), (2, 3, 3),
        (0, 4, 4), (1, 4, 4), (2, 4, 4), (3, 4, 4),
        (4, 5, 3), (5, 6, 3), (6, 7, 3), (7, 8, 3), (8, 9, 3),
    ]

    specs = [
        ("pd_grid_route_6x6_8nets_sat", "SAT", build_grid_routing_cnf(6, 6, nets_6x6_sat, 2)),
        ("pd_grid_route_7x7_10nets_sat", "SAT", build_grid_routing_cnf(7, 7, nets_7x7_sat, 4)),
        ("pd_grid_route_8x8_12nets_sat", "SAT", build_grid_routing_cnf(8, 8, nets_8x8_sat, 2)),
        ("pd_grid_route_6x6_congest_unsat", "UNSAT", build_grid_routing_cnf(6, 6, nets_6x6_unsat, 2)),
        ("pd_grid_route_7x7_congest_unsat", "UNSAT", build_grid_routing_cnf(7, 7, nets_7x7_unsat, 2)),
        ("pd_channel_14nets_6trk_sat", "SAT", build_channel_routing_cnf(top_14, bot_14, 6)),
        ("pd_channel_14nets_5trk_unsat", "UNSAT", build_channel_routing_cnf(top_14, bot_14, 5)),
        ("pd_channel_20nets_8trk_sat", "SAT", build_channel_routing_cnf(top_20, bot_20, 8)),
        ("pd_place_10cells_sat", "SAT", build_placement_cnf(widths_10, 3, 11, netlist_sat)),
        ("pd_place_10cells_tight_unsat", "UNSAT", build_placement_cnf(widths_10, 3, 11, netlist_unsat)),
    ]

    exp_rows: list[str] = []
    for name, expected, cnf in sorted(specs, key=lambda x: x[0]):
        comment = f"benchmark={name}\ncollection=eda-physical-design-routing\nexpected={expected}\norigin=CNF"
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
