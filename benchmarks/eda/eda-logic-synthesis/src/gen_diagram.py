#!/usr/bin/env python3
"""Generate standalone SVG diagram (`diagram.svg`) for `eda-logic-synthesis`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def build_svg() -> str:
    W, H = 920, 440
    font = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="EDA Exact Logic Synthesis and K-LUT Technology Mapping">',
        "  <defs>",
        '    <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#2563eb"/></marker>',
        '    <marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#7c3aed"/></marker>',
        "  </defs>",
        f'  <rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{font}">',
        '    <text x="28" y="34" font-size="17.5" font-weight="700" fill="#0f172a">EDA Logic Synthesis: Exact Minimum-Gate Networks &amp; 4-LUT Mapping</text>',
        '    <text x="28" y="53" font-size="11.8" fill="#475569">Knuth / Haaswijk SSV exact synthesis (Full Adder, 2-bit Comparator, Keccak χ₃ S-box) &amp; area-optimal 4-LUT covering</text>',
        '    <rect x="744" y="18" width="150" height="24" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.2"/>',
        '    <text x="819" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">4 SAT · 4 UNSAT</text>',
        '    <line x1="24" y1="65" x2="896" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
        # Left: Exact Synthesis DAG
        '    <rect x="24" y="78" width="430" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="102" font-size="13" font-weight="700" fill="#0f172a">1. Exact Minimum-Gate Boolean Synthesis (SSV)</text>',
        '    <text x="40" y="119" font-size="10.2" fill="#475569">Select r binary normal operators fᵢ(xⱼ, xₖ) matching all 2ⁿ truth-table rows</text>',
        '    <rect x="44" y="138" width="110" height="44" rx="7" fill="#ffffff" stroke="#334155" stroke-width="1.4"/>',
        '    <text x="99" y="157" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">Target Spec</text>',
        '    <text x="99" y="172" text-anchor="middle" font-size="9.5" fill="#475569">Truth Table f(x)</text>',
        '    <line x1="154" y1="160" x2="180" y2="160" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-b)"/>',
        '    <rect x="182" y="138" width="122" height="44" rx="7" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>',
        '    <text x="243" y="157" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1d4ed8">r-Gate Network</text>',
        '    <text x="243" y="172" text-anchor="middle" font-size="9.5" fill="#475569">Colex Sym-Break</text>',
        '    <line x1="304" y1="160" x2="328" y2="160" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-b)"/>',
        '    <rect x="330" y="138" width="108" height="44" rx="7" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>',
        '    <text x="384" y="156" text-anchor="middle" font-size="10" font-weight="700" fill="#15803d">r = r* : SAT</text>',
        '    <text x="384" y="172" text-anchor="middle" font-size="10" font-weight="700" fill="#dc2626">r*-1 : UNSAT</text>',
        # Tight gate count table inside left panel
        '    <rect x="44" y="202" width="394" height="196" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2"/>',
        '    <text x="60" y="226" font-size="11.5" font-weight="700" fill="#0f172a">Exact Optimality Thresholds (r* vs r*-1)</text>',
        '    <text x="60" y="256" font-size="10.8" fill="#0f172a">• 3-in Full Adder (sum, carry):  r* = 5 gates (SAT) / 4 (UNSAT)</text>',
        '    <text x="60" y="286" font-size="10.8" fill="#0f172a">• 4-in 2-bit Comparator (&gt;, =):  r* = 7 gates (SAT) / 6 (UNSAT)</text>',
        '    <text x="60" y="316" font-size="10.8" fill="#0f172a">• 3-bit Keccak χ₃ S-box:         r* = 6 gates (SAT) / 5 (UNSAT)</text>',
        '    <text x="60" y="352" font-size="10" fill="#475569">Proves tight Boolean circuit complexity lower bounds over</text>',
        '    <text x="60" y="368" font-size="10" fill="#475569">all 10 normal 2-input gates with colexicographic symmetry</text>',
        '    <text x="60" y="384" font-size="10" fill="#475569">breaking and irredundant-use constraints.</text>',
        # Right: K-LUT Technology Mapping
        '    <rect x="466" y="78" width="430" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="482" y="102" font-size="13" font-weight="700" fill="#0f172a">2. Area-Optimal 4-LUT Technology Mapping</text>',
        '    <text x="482" y="119" font-size="10.2" fill="#475569">Cover a 4-bit CLA/ALU AIG using ≤ M K-feasible cuts (K ≤ 4)</text>',
        '    <rect x="486" y="146" width="112" height="72" rx="8" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>',
        '    <text x="542" y="176" text-anchor="middle" font-size="11.5" font-weight="700" fill="#6d28d9">4-LUT Cut A</text>',
        '    <text x="542" y="196" text-anchor="middle" font-size="9.5" fill="#475569">|leaves| ≤ 4</text>',
        '    <rect x="626" y="146" width="112" height="72" rx="8" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>',
        '    <text x="682" y="176" text-anchor="middle" font-size="11.5" font-weight="700" fill="#6d28d9">4-LUT Cut B</text>',
        '    <text x="682" y="196" text-anchor="middle" font-size="9.5" fill="#475569">|leaves| ≤ 4</text>',
        '    <rect x="766" y="146" width="110" height="72" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>',
        '    <text x="821" y="176" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1d4ed8">Sinz ≤ M</text>',
        '    <text x="821" y="196" text-anchor="middle" font-size="9.5" fill="#475569">Area Budget</text>',
        '    <line x1="598" y1="182" x2="624" y2="182" stroke="#7c3aed" stroke-width="1.8" marker-end="url(#arr-p)"/>',
        '    <line x1="738" y1="182" x2="764" y2="182" stroke="#7c3aed" stroke-width="1.8" marker-end="url(#arr-p)"/>',
        '    <rect x="486" y="238" width="390" height="160" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2"/>',
        '    <text x="502" y="264" font-size="11.5" font-weight="700" fill="#0f172a">Cut-Covering Clause Semantics</text>',
        '    <text x="502" y="292" font-size="10.5" fill="#0f172a">• Every Primary Output gate must be mapped: mapped(po)</text>',
        '    <text x="502" y="316" font-size="10.5" fill="#0f172a">• Selecting cut C at node v forces all internal leaves u ∈ C</text>',
        '    <text x="502" y="340" font-size="10.5" fill="#0f172a">• Sinz sequential counter bounds Σ mapped(v) ≤ M</text>',
        '    <text x="502" y="374" font-size="10.5" font-weight="700" fill="#15803d">Tight boundary: M* LUTs (SAT) vs M*-1 LUTs (UNSAT)</text>',
        "  </g>",
        "</svg>",
    ]
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    (Path(__file__).resolve().parent.parent / "diagram.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
