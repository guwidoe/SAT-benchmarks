#!/usr/bin/env python3
"""Generate the illustrative SVG (`diagram.svg`) for `social-golfer`.

Standalone Python 3 stdlib only. Writes `../diagram.svg`, re-checks the embedded
Kirkman schedule and the ladder against `../expected.tsv`, and validates the XML.
"""
from __future__ import annotations

import itertools
import xml.etree.ElementTree as ET
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
OUT_SVG = SUITE / "diagram.svg"
FONT_SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Kirkman's schoolgirls SGP(5,3,7) in the SB1-SB3 canonical form used by
# sgp_g5_p3_w7.cnf (from solutions/sgp_g5_p3_w7.model.xz).
KIRKMAN = [
    [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11], [12, 13, 14]],
    [[0, 3, 8], [1, 6, 10], [2, 4, 12], [5, 11, 14], [7, 9, 13]],
    [[0, 5, 9], [1, 3, 7], [2, 10, 13], [4, 6, 14], [8, 11, 12]],
    [[0, 4, 13], [1, 8, 14], [2, 3, 11], [5, 7, 10], [6, 9, 12]],
    [[0, 7, 12], [1, 11, 13], [2, 5, 6], [3, 9, 14], [4, 8, 10]],
    [[0, 10, 14], [1, 5, 12], [2, 8, 9], [3, 6, 13], [4, 7, 11]],
    [[0, 6, 11], [1, 4, 9], [2, 7, 14], [3, 10, 12], [5, 8, 13]],
]

# (g, p, [(w, note)], label) ladder rows; verdicts are read from expected.tsv.
LADDER = [
    (4, 3, [(4, ""), (5, "Rees–Stinson")]),
    (5, 3, [(7, "Kirkman"), (8, "counting")]),
    (4, 4, [(5, "AG(2,4)"), (6, "counting")]),
    (5, 4, [(5, ""), (6, "Kreher et al.")]),
    (5, 5, [(6, "AG(2,5)"), (7, "counting")]),
    (6, 6, [(3, ""), (4, "36 officers")]),
    (6, 5, [(5, ""), (6, ""), (7, "open")]),
    (7, 5, [(6, ""), (7, ""), (8, "open")]),
    (8, 4, [(6, ""), (7, ""), (8, ""), (9, ""), (10, ""), (11, "counting")]),
    (9, 5, [(6, ""), (10, "new"), (11, "open")]),
    (10, 10, [(3, ""), (4, ""), (5, "3 MOLS(10)"), (11, "Lam")]),
    (7, 7, [(4, ""), (8, "AG(2,7)")]),
    (11, 6, [(12, "new")]),
    (13, 7, [(14, "new")]),
]

COLORS = {
    "SAT": ("#ecfdf5", "#059669", "#047857"),
    "UNSAT": ("#fef2f2", "#dc2626", "#b91c1c"),
    "UNKNOWN": ("#fffbeb", "#d97706", "#b45309"),
}
GROUP_FILLS = ["#dbeafe", "#fce7f3", "#dcfce7", "#fef9c3", "#ede9fe"]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def load_expected() -> dict[str, str]:
    out = {}
    for line in (SUITE / "expected.tsv").read_text().splitlines():
        name, verdict = line.split("\t")
        out[name] = verdict
    return out


def check_kirkman() -> None:
    met = set()
    for week in KIRKMAN:
        assert sorted(x for grp in week for x in grp) == list(range(15))
        for grp in week:
            for pair in itertools.combinations(sorted(grp), 2):
                assert pair not in met, pair
                met.add(pair)
    assert len(met) == 105  # every pair of 15 golfers meets exactly once


def build_svg() -> str:
    W, H = 940, 504
    check_kirkman()
    expected = load_expected()
    counts = {v: sum(1 for x in expected.values() if x == v) for v in COLORS}

    p: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'role="img" aria-label="Social Golfer Problem schedules and SAT/UNSAT week ladders">',
        f'  <rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{FONT_SANS}">',
        '    <text x="26" y="34" font-size="17.5" font-weight="700" fill="#0f172a">'
        'Social Golfer Problem — SGP(g, p, w) Decision Instances (social-golfer)</text>',
        '    <text x="26" y="53" font-size="11.6" fill="#475569">'
        'g·p golfers, g groups of p, w weeks, no pair twice · one-hot x(week, golfer, group) + '
        'sequential counters + meeting vars · SB1–SB3 symmetry breaking</text>',
    ]
    badge = f'{counts["SAT"]} SAT · {counts["UNSAT"]} UNSAT · {counts["UNKNOWN"]} UNKNOWN'
    p += [
        '    <rect x="700" y="18" width="216" height="24" rx="12" fill="#f1f5f9" stroke="#64748b" stroke-width="1.2"/>',
        f'    <text x="808" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{esc(badge)}</text>',
        '    <line x1="24" y1="65" x2="916" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
    ]

    # Panel 1: Kirkman schedule
    px, py, pw, ph = 24, 78, 404, 404
    p += [
        f'    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        f'    <text x="{px + 16}" y="{py + 23}" font-size="13" font-weight="700" fill="#0f172a">'
        '1. Kirkman’s Schoolgirls SGP(5, 3, 7) — sgp_g5_p3_w7</text>',
        f'    <text x="{px + 16}" y="{py + 39}" font-size="10.2" fill="#475569">'
        'Canonical witness: all 105 pairs of 15 golfers meet exactly once</text>',
    ]
    gx0, gy0 = px + 62, py + 70
    cw, ch, gap = 62, 34, 4
    for j in range(5):
        p.append(f'    <text x="{gx0 + j * (cw + gap) + cw / 2}" y="{gy0 - 10}" text-anchor="middle" '
                 f'font-size="10" font-weight="700" fill="#64748b">group {j}</text>')
    for k, week in enumerate(KIRKMAN):
        y = gy0 + k * (ch + 7)
        p.append(f'    <text x="{px + 18}" y="{y + 21}" font-size="10.5" font-weight="700" fill="#334155">week {k}</text>')
        for j, grp in enumerate(week):
            x = gx0 + j * (cw + gap)
            fill = GROUP_FILLS[j]
            p.append(f'    <rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="6" fill="{fill}" stroke="#94a3b8" stroke-width="0.8"/>')
            for t, g in enumerate(grp):
                sb2 = k > 0 and g == j and g < 3
                sb3 = k > 0 and g == 3
                color = "#1d4ed8" if sb2 else ("#b45309" if sb3 else "#0f172a")
                weight = "700" if sb2 or sb3 else "400"
                p.append(f'    <text x="{x + 13 + t * 18}" y="{y + 21.5}" text-anchor="middle" font-size="11.5" '
                         f'font-weight="{weight}" fill="{color}" font-family="{FONT_MONO}">{g}</text>')
    ly = gy0 + 7 * (ch + 7) + 6
    p += [
        f'    <text x="{px + 18}" y="{ly}" font-size="10" fill="#475569">SB1: week 0 is fixed</text>',
        f'    <text x="{px + 18}" y="{ly + 15}" font-size="10" font-weight="700" fill="#1d4ed8">'
        'SB2: golfer i &lt; p sits in group i (blue)</text>',
        f'    <text x="{px + 18}" y="{ly + 30}" font-size="10" font-weight="700" fill="#b45309">'
        'SB3: weeks 1..6 sorted by the group of golfer p = 3 (amber)</text>',
    ]

    # Panel 2: ladders
    qx, qy, qw, qh = 444, 78, 472, 404
    p += [
        f'    <rect x="{qx}" y="{qy}" width="{qw}" height="{qh}" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        f'    <text x="{qx + 16}" y="{qy + 23}" font-size="13" font-weight="700" fill="#0f172a">'
        '2. Week Ladders and SAT/UNSAT Boundaries (symmetry-broken)</text>',
        f'    <text x="{qx + 16}" y="{qy + 39}" font-size="10.2" fill="#475569">'
        'Chip = one instance, labelled w; colour from expected.tsv; note = verdict source</text>',
    ]
    ry0, rh = qy + 54, 22
    chip_w = 52
    for r, (g, pp, cells) in enumerate(LADDER):
        y = ry0 + r * rh
        p.append(f'    <text x="{qx + 16}" y="{y + 12}" font-size="10.5" font-weight="700" fill="#334155" '
                 f'font-family="{FONT_MONO}">{g}-{pp}</text>')
        x = qx + 62
        for w, note in cells:
            name = f"sgp_g{g}_p{pp}_w{w}.cnf"
            verdict = expected[name]
            bg, stroke, fg = COLORS[verdict]
            cwid = chip_w + (14 if note and len(note) <= 4 else 0)
            p.append(f'    <rect x="{x}" y="{y}" width="{cwid}" height="17" rx="8.5" fill="{bg}" stroke="{stroke}" stroke-width="1"/>')
            label = f"w={w}" + (f" {note}" if note and len(note) <= 4 else "")
            p.append(f'    <text x="{x + cwid / 2}" y="{y + 12}" text-anchor="middle" font-size="9.6" '
                     f'font-weight="700" fill="{fg}">{esc(label)}</text>')
            x += cwid + 5
        notes = [n for _, n in cells if n and len(n) > 4]
        if notes:
            x += 10
            p.append(f'    <text x="{x}" y="{y + 12}" font-size="9.4" fill="#64748b">{esc(" · ".join(notes))}</text>')
    ky = qy + qh - 16
    kx = qx + 16
    for verdict in ("SAT", "UNSAT", "UNKNOWN"):
        bg, stroke, fg = COLORS[verdict]
        p.append(f'    <rect x="{kx}" y="{ky - 11}" width="14" height="14" rx="7" fill="{bg}" stroke="{stroke}"/>')
        p.append(f'    <text x="{kx + 20}" y="{ky}" font-size="10" fill="#334155">{verdict}</text>')
        kx += 92
    p.append(f'    <text x="{kx}" y="{ky}" font-size="9.6" fill="#64748b">+ 5 _nosb variants (4-3, 5-4, 8-4-10)</text>')

    p += ["  </g>", "</svg>"]
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    OUT_SVG.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT_SVG}")


if __name__ == "__main__":
    main()
