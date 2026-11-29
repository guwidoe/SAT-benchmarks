#!/usr/bin/env python3
"""DIMACS CNF encoding of the equal-group-size Social Golfer Problem.

SGP(g, p, w): v = g*p golfers play for w weeks; each week they are partitioned
into g groups of p, and no two golfers share a group more than once.

Zero dependencies (Python 3.9+). Subcommands:

  gen     write the CNF (and a .map.json layout sidecar) for one instance
  decode  turn a solver model into a schedule and check it independently
  model   turn a known schedule into a full satisfying assignment of the CNF

Encoding (variables are 1-based DIMACS ids, layout recorded in the sidecar):

  x(k,i,j)  golfer i plays in group j in week k        (v*g*w variables)
  m(a,b,k)  golfers a < b share a group in week k       (C(v,2)*w variables)
  s(...)    sequential-counter auxiliaries (Sinz 2005), one counter per
            (week, group)

  1. Each golfer plays in exactly one group per week: one at-least-one clause
     and pairwise at-most-one clauses over its g group variables.
  2. Each group holds at most p golfers: a sequential counter over the v golfer
     variables of that (week, group). With (1) and v = g*p this forces exactly p.
  3. Meetings: for every pair a < b, week k and group j,
     (-x(k,a,j) | -x(k,b,j) | m(a,b,k)); only this direction is needed.
     Pairwise at-most-one over the weeks of m(a,b,.) says no pair meets twice.

Symmetry breaking (on by default, sound whenever p <= g and w >= 1):

  SB1  Week 0 is canonical: golfer i plays in group floor(i/p). Any solution
       becomes one by relabelling golfers.
  SB2  In every week k >= 1, golfer i plays in group i for i < p. Golfers
       0..p-1 met in week 0, so they occupy distinct groups in every later
       week; relabel that week's groups. This leaves week 0 untouched.
  SB3  Weeks 1..w-1 are ordered by the group of golfer p (non-decreasing).
       Permuting weeks 1..w-1 preserves SB1 and SB2, so a solution can be
       sorted by this key.

`--no-symbreak` omits SB1-SB3 and yields the plain model.
"""

from __future__ import annotations

import argparse
import itertools
import json
import lzma
import sys
from pathlib import Path

ENCODING_VERSION = "1.0.0"


def open_text(path: Path, mode: str):
    if str(path).endswith(".xz"):
        return lzma.open(path, mode + "t", encoding="ascii")
    return open(path, mode, encoding="ascii")


class Layout:
    """Variable numbering for one SGP(g, p, w) instance."""

    def __init__(self, g: int, p: int, w: int):
        if g < 1 or p < 1 or w < 1:
            raise ValueError("g, p and w must be positive")
        self.g, self.p, self.w = g, p, w
        self.v = g * p
        self.x_base = 1
        self.x_count = self.v * g * w
        self.m_base = self.x_base + self.x_count
        self.pair_count = self.v * (self.v - 1) // 2
        self.m_count = self.pair_count * w
        self.s_base = self.m_base + self.m_count
        # One counter per (week, group): (v-1) * p auxiliaries.
        self.s_per_counter = (self.v - 1) * p
        self.s_count = self.s_per_counter * g * w
        self.num_vars = self.s_base + self.s_count - 1

    def x(self, k: int, i: int, j: int) -> int:
        return self.x_base + (k * self.v + i) * self.g + j

    def pair_index(self, a: int, b: int) -> int:
        # a < b; row-major index into the strict upper triangle.
        return a * self.v - a * (a + 1) // 2 + (b - a - 1)

    def m(self, a: int, b: int, k: int) -> int:
        return self.m_base + self.pair_index(a, b) * self.w + k

    def s(self, k: int, j: int, i: int, c: int) -> int:
        # Counter of (week k, group j): s(i, c) for prefix i in 0..v-2 and
        # threshold c in 0..p-1 means "at least c+1 of golfers 0..i are here".
        counter = k * self.g + j
        return self.s_base + counter * self.s_per_counter + i * self.p + c

    def to_json(self, symbreak: bool) -> dict:
        return {
            "problem": "social-golfer",
            "encoding_version": ENCODING_VERSION,
            "parameters": {"g": self.g, "p": self.p, "w": self.w, "v": self.v},
            "symmetry_breaking": symbreak,
            "num_vars": self.num_vars,
            "variables": {
                "x": {
                    "meaning": "golfer i plays in group j in week k",
                    "formula": "1 + (k*v + i)*g + j",
                    "first": self.x_base,
                    "count": self.x_count,
                },
                "m": {
                    "meaning": "golfers a<b share a group in week k",
                    "formula": "m_first + pair(a,b)*w + k, pair(a,b) = a*v - a*(a+1)/2 + (b-a-1)",
                    "first": self.m_base,
                    "count": self.m_count,
                },
                "s": {
                    "meaning": "sequential counter of (week k, group j): at least c+1 of golfers 0..i present",
                    "formula": "s_first + (k*g + j)*(v-1)*p + i*p + c",
                    "first": self.s_base,
                    "count": self.s_count,
                },
            },
        }


def at_most_k(lits: list[int], k: int, aux) -> list[list[int]]:
    """Sinz sequential counter: at most k of lits are true. aux(i, c) -> var."""
    n = len(lits)
    if k >= n:
        return []
    if k == 0:
        return [[-l] for l in lits]
    cls = [[-lits[0], aux(0, 0)]]
    for c in range(1, k):
        cls.append([-aux(0, c)])
    for i in range(1, n - 1):
        x = lits[i]
        cls.append([-x, aux(i, 0)])
        cls.append([-aux(i - 1, 0), aux(i, 0)])
        for c in range(1, k):
            cls.append([-x, -aux(i - 1, c - 1), aux(i, c)])
            cls.append([-aux(i - 1, c), aux(i, c)])
        cls.append([-x, -aux(i - 1, k - 1)])
    cls.append([-lits[n - 1], -aux(n - 2, k - 1)])
    return cls


def encode(g: int, p: int, w: int, symbreak: bool = True):
    """Return (layout, clauses) for SGP(g, p, w)."""
    if symbreak and p > g:
        raise ValueError("symmetry breaking assumes p <= g (otherwise w <= 1 anyway)")
    L = Layout(g, p, w)
    v = L.v
    cls: list[list[int]] = []

    # 1. exactly one group per golfer per week
    for k in range(w):
        for i in range(v):
            row = [L.x(k, i, j) for j in range(g)]
            cls.append(row)
            for a, b in itertools.combinations(row, 2):
                cls.append([-a, -b])

    # 2. at most p golfers per group
    for k in range(w):
        for j in range(g):
            lits = [L.x(k, i, j) for i in range(v)]
            cls.extend(at_most_k(lits, p, lambda i, c, k=k, j=j: L.s(k, j, i, c)))

    # 3. pairs meet at most once
    for a, b in itertools.combinations(range(v), 2):
        for k in range(w):
            mv = L.m(a, b, k)
            for j in range(g):
                cls.append([-L.x(k, a, j), -L.x(k, b, j), mv])
        for k1, k2 in itertools.combinations(range(w), 2):
            cls.append([-L.m(a, b, k1), -L.m(a, b, k2)])

    if symbreak:
        # SB1: canonical week 0
        for i in range(v):
            cls.append([L.x(0, i, i // p)])
        # SB2: golfers 0..p-1 fix the group labels of every later week
        for k in range(1, w):
            for i in range(p):
                cls.append([L.x(k, i, i)])
        # SB3: weeks 1..w-1 non-decreasing in the group of golfer p
        if v > p:
            for k in range(1, w - 1):
                for j in range(g):
                    cls.append([-L.x(k + 1, p, j)] + [L.x(k, p, jj) for jj in range(j + 1)])
    return L, cls


def write_dimacs(path: Path, L: Layout, cls, symbreak: bool, extra_comments=()):
    with open_text(path, "w") as f:
        f.write(f"c Social Golfer Problem SGP(g={L.g}, p={L.p}, w={L.w}): "
                f"{L.v} golfers, {L.g} groups of {L.p}, {L.w} weeks\n")
        f.write(f"c encoding sgp_sat.py v{ENCODING_VERSION}: one-hot x(week,golfer,group), "
                f"sequential-counter group sizes, meeting vars m(a,b,week)\n")
        f.write(f"c symmetry breaking: {'SB1+SB2+SB3' if symbreak else 'none'}\n")
        f.write(f"c x(k,i,j) = 1 + (k*{L.v} + i)*{L.g} + j  for k<{L.w}, i<{L.v}, j<{L.g}\n")
        for line in extra_comments:
            f.write(f"c {line}\n")
        f.write(f"p cnf {L.num_vars} {len(cls)}\n")
        for c in cls:
            f.write(" ".join(map(str, c)))
            f.write(" 0\n")


# ---------------------------------------------------------------- schedules

def validate_schedule(weeks, g: int, p: int, w: int) -> None:
    """Raise ValueError unless weeks is a valid SGP(g, p, w) schedule."""
    v = g * p
    if len(weeks) != w:
        raise ValueError(f"expected {w} weeks, got {len(weeks)}")
    met = set()
    for k, groups in enumerate(weeks):
        if len(groups) != g or any(len(grp) != p for grp in groups):
            raise ValueError(f"week {k}: expected {g} groups of {p}")
        players = sorted(x for grp in groups for x in grp)
        if players != list(range(v)):
            raise ValueError(f"week {k}: not a partition of golfers 0..{v - 1}")
        for grp in groups:
            for a, b in itertools.combinations(sorted(grp), 2):
                if (a, b) in met:
                    raise ValueError(f"golfers {a} and {b} meet twice (again in week {k})")
                met.add((a, b))


def canonicalize(weeks, g: int, p: int):
    """Apply the SB1-SB3 normalisation to a valid schedule.

    Returns weeks as lists of g groups indexed by group label (label j is the
    j-th list), so the result can be turned into x(k, i, j) directly.
    """
    w = len(weeks)
    # SB1: relabel golfers so week 0 is [[0..p-1], [p..2p-1], ...]
    relabel = {}
    for j, grp in enumerate(weeks[0]):
        for t, golfer in enumerate(grp):
            relabel[golfer] = j * p + t
    renamed = [[sorted(relabel[x] for x in grp) for grp in groups] for groups in weeks]
    out = [renamed[0]]
    for groups in renamed[1:]:
        # SB2: group holding golfer i (< p) gets label i
        labelled = [None] * g
        rest = []
        for grp in groups:
            low = [x for x in grp if x < p]
            if len(low) > 1:
                raise ValueError("golfers of the first week-0 group meet again")
            if low:
                labelled[low[0]] = grp
            else:
                rest.append(grp)
        rest.sort()
        for j in range(p, g):
            labelled[j] = rest[j - p]
        out.append(labelled)
    if w > 2 and g * p > p:
        def key(groups):
            return next(j for j, grp in enumerate(groups) if p in grp)
        out = [out[0]] + sorted(out[1:], key=key)
    return out


def assignment_from_schedule(weeks, L: Layout, symbreak: bool) -> list[bool]:
    """Full assignment (index 1..num_vars) satisfying the CNF for this schedule."""
    validate_schedule(weeks, L.g, L.p, L.w)
    if symbreak:
        weeks = canonicalize(weeks, L.g, L.p)
    val = [False] * (L.num_vars + 1)
    group_of = [[None] * L.v for _ in range(L.w)]
    for k, groups in enumerate(weeks):
        for j, grp in enumerate(groups):
            for i in grp:
                val[L.x(k, i, j)] = True
                group_of[k][i] = j
    for k in range(L.w):
        for a, b in itertools.combinations(range(L.v), 2):
            if group_of[k][a] == group_of[k][b]:
                val[L.m(a, b, k)] = True
        for j in range(L.g):
            count = 0
            for i in range(L.v - 1):
                count += group_of[k][i] == j
                for c in range(L.p):
                    val[L.s(k, j, i, c)] = count >= c + 1
    return val


def schedule_from_assignment(val, L: Layout):
    """Read the x variables of a model back into weeks (groups indexed by label)."""
    weeks = []
    for k in range(L.w):
        groups = [[] for _ in range(L.g)]
        for i in range(L.v):
            js = [j for j in range(L.g) if val[L.x(k, i, j)]]
            if len(js) != 1:
                raise ValueError(f"week {k}: golfer {i} is in {len(js)} groups")
            groups[js[0]].append(i)
        weeks.append(groups)
    return weeks


def check_clauses(cls, val) -> int | None:
    """Index of the first falsified clause, or None."""
    for idx, c in enumerate(cls):
        if not any(val[l] if l > 0 else not val[-l] for l in c):
            return idx
    return None


def read_dimacs(path: Path) -> tuple[int, list[list[int]]]:
    """Parse a DIMACS CNF file (plain or .xz) into (num_vars, clauses)."""
    num_vars, clauses, cur = 0, [], []
    with open_text(path, "r") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0] == "c":
                continue
            if parts[0] == "p":
                num_vars = int(parts[2])
                continue
            for tok in parts:
                lit = int(tok)
                if lit == 0:
                    clauses.append(cur)
                    cur = []
                else:
                    cur.append(lit)
    if cur:
        clauses.append(cur)
    return num_vars, clauses


def read_model(path: Path, num_vars: int) -> list[bool]:
    """Parse a model: SAT-competition 'v' lines or bare integers; '0' ends."""
    val = [False] * (num_vars + 1)
    with open_text(path, "r") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0] in ("c", "s"):
                continue
            if parts[0] == "v":
                parts = parts[1:]
            for tok in parts:
                lit = int(tok)
                if lit == 0:
                    continue
                if abs(lit) <= num_vars:
                    val[abs(lit)] = lit > 0
    return val


def write_model(path: Path, val) -> None:
    with open_text(path, "w") as f:
        f.write("s SATISFIABLE\n")
        lits = [str(i if val[i] else -i) for i in range(1, len(val))] + ["0"]
        for start in range(0, len(lits), 20):
            f.write("v " + " ".join(lits[start:start + 20]) + "\n")


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("gen", "decode", "model"):
        sp = sub.add_parser(name)
        sp.add_argument("--g", type=int, required=True, help="groups per week")
        sp.add_argument("--p", type=int, required=True, help="golfers per group")
        sp.add_argument("--w", type=int, required=True, help="weeks")
        sp.add_argument("--no-symbreak", action="store_true")
    sub.choices["gen"].add_argument("-o", "--output", type=Path, required=True,
                                    help="CNF path (.cnf or .cnf.xz); a .map.json sidecar is written next to it")
    sub.choices["decode"].add_argument("model", type=Path, help="solver output with 'v' lines")
    sub.choices["decode"].add_argument("--cnf", type=Path, help="also check every clause of this CNF")
    sub.choices["model"].add_argument("schedule", type=Path, help='JSON with "weeks": [[[golfers]...]...]')
    sub.choices["model"].add_argument("-o", "--output", type=Path, required=True)
    args = ap.parse_args(argv)
    symbreak = not args.no_symbreak

    if args.cmd == "gen":
        L, cls = encode(args.g, args.p, args.w, symbreak)
        write_dimacs(args.output, L, cls, symbreak)
        stem = args.output.name.removesuffix(".xz").removesuffix(".cnf")
        sidecar = args.output.with_name(stem + ".map.json")
        sidecar.write_text(json.dumps(L.to_json(symbreak), indent=2) + "\n")
        print(f"{args.output}: {L.num_vars} vars, {len(cls)} clauses")
        return 0

    L = Layout(args.g, args.p, args.w)
    if args.cmd == "decode":
        num_vars = L.num_vars
        if args.cnf:
            num_vars, cls = read_dimacs(args.cnf)
            if num_vars < L.num_vars:
                print(f"{args.cnf} has {num_vars} variables; SGP({L.g},{L.p},{L.w}) needs {L.num_vars}",
                      file=sys.stderr)
                return 1
        val = read_model(args.model, num_vars)
        weeks = schedule_from_assignment(val, L)
        validate_schedule(weeks, L.g, L.p, L.w)
        if args.cnf:
            bad = check_clauses(cls, val)
            if bad is not None:
                print(f"model falsifies clause {bad}", file=sys.stderr)
                return 1
        json.dump({"parameters": {"g": L.g, "p": L.p, "w": L.w}, "weeks": weeks}, sys.stdout)
        print()
        print(f"valid SGP({L.g},{L.p},{L.w}) schedule", file=sys.stderr)
        return 0

    weeks = json.loads(args.schedule.read_text())["weeks"]
    val = assignment_from_schedule(weeks, L, symbreak)
    _, cls = encode(args.g, args.p, args.w, symbreak)
    bad = check_clauses(cls, val)
    if bad is not None:
        print(f"internal error: assignment falsifies clause {bad}", file=sys.stderr)
        return 1
    write_model(args.output, val)
    return 0


if __name__ == "__main__":
    sys.exit(main())
