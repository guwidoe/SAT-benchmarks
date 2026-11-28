#!/usr/bin/env python3
"""Generate standalone SVG diagram (`diagram.svg`) for `eda-atpg-fault-analysis`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def build_svg() -> str:
    W, H = 920, 440
    font = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="EDA SAT-Based ATPG and Redundant Fault Analysis">',
        "  <defs>",
        '    <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#2563eb"/></marker>',
        '    <marker id="arr-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#dc2626"/></marker>',
        "  </defs>",
        f'  <rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{font}">',
        '    <text x="28" y="34" font-size="17.5" font-weight="700" fill="#0f172a">EDA Automatic Test Pattern Generation (ATPG) &amp; Fault Redundancy</text>',
        '    <text x="28" y="53" font-size="11.8" fill="#475569">Larrabee dual-circuit fault excitation &amp; propagation (stuck-at, launch-on-capture delay, TMR/ECC redundant masking)</text>',
        '    <rect x="744" y="18" width="150" height="24" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.2"/>',
        '    <text x="819" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">6 SAT · 4 UNSAT</text>',
        '    <line x1="24" y1="65" x2="896" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
        # Left: Larrabee ATPG diagram
        '    <rect x="24" y="78" width="530" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="102" font-size="13" font-weight="700" fill="#0f172a">SAT-Based ATPG Dual-Copy Formulation (Larrabee 1992)</text>',
        '    <rect x="44" y="184" width="76" height="90" rx="8" fill="#ffffff" stroke="#334155" stroke-width="1.5"/>',
        '    <text x="82" y="220" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Test</text>',
        '    <text x="82" y="236" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Vector x</text>',
        '    <path d="M120 212 L144 212 L144 166 L168 166" fill="none" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-b)"/>',
        '    <path d="M120 248 L144 248 L144 294 L168 294" fill="none" stroke="#dc2626" stroke-width="2" marker-end="url(#arr-r)"/>',
        '    <rect x="170" y="124" width="200" height="84" rx="9" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>',
        '    <text x="270" y="152" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">Fault-Free Circuit C</text>',
        '    <text x="270" y="172" text-anchor="middle" font-size="10" fill="#475569">Excitation: w_good ≠ v_stuck</text>',
        '    <text x="270" y="190" text-anchor="middle" font-size="9.5" fill="#1d4ed8">ALU / CLA / Wallace / ECC</text>',
        '    <rect x="170" y="252" width="200" height="84" rx="9" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>',
        '    <text x="270" y="280" text-anchor="middle" font-size="12" font-weight="700" fill="#b91c1c">Faulty Circuit C_f</text>',
        '    <text x="270" y="300" text-anchor="middle" font-size="10" fill="#475569">Wire w stuck-at-0 / stuck-at-1</text>',
        '    <text x="270" y="318" text-anchor="middle" font-size="9.5" fill="#b91c1c">or 2-Frame Path Delay Fault</text>',
        '    <path d="M370 166 L402 166 L402 216 L422 216" fill="none" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-b)"/>',
        '    <path d="M370 294 L402 294 L402 246 L422 246" fill="none" stroke="#dc2626" stroke-width="2" marker-end="url(#arr-r)"/>',
        '    <rect x="424" y="186" width="114" height="90" rx="9" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>',
        '    <text x="481" y="212" text-anchor="middle" font-size="11.5" font-weight="700" fill="#854d0e">Observe ⋁ΔO</text>',
        '    <text x="481" y="232" text-anchor="middle" font-size="10" font-weight="700" fill="#2563eb">SAT: Testable</text>',
        '    <text x="481" y="250" text-anchor="middle" font-size="10" font-weight="700" fill="#15803d">UNSAT: Redundant</text>',
        '    <text x="288" y="380" text-anchor="middle" font-size="10.2" fill="#475569">UNSAT proves untestable faults (TMR voter, ECC syndrome, carry-skip bypass)</text>',
        # Right: Fault catalog
        '    <rect x="570" y="78" width="326" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="586" y="102" font-size="13" font-weight="700" fill="#0f172a">10 Stuck-At &amp; Delay Fault Benchmarks</text>',
    ]
    rows = [
        ("16b ALU deep propagate SA0", "SAT", "#2563eb"),
        ("16b ALU bit-11 generate SA1", "SAT", "#2563eb"),
        ("32b Hierarchical CLA group-P SA0", "SAT", "#2563eb"),
        ("8×8 Wallace mid-stage carry SA0", "SAT", "#2563eb"),
        ("8×8 Wallace partial product SA1", "SAT", "#2563eb"),
        ("12b ALU 2-Frame Path Delay Rise", "SAT", "#2563eb"),
        ("12b TMR 2-of-3 Voter Masked SA0", "UNSAT", "#15803d"),
        ("16b Carry-Skip Redundant Bypass", "UNSAT", "#15803d"),
        ("6×6 Mult Dual-Rail Checker SA0", "UNSAT", "#15803d"),
        ("Hamming(12,8) ECC Corrected SA1", "UNSAT", "#15803d"),
    ]
    for idx, (label, v, col) in enumerate(rows):
        y = 128 + idx * 28
        p.append(f'    <rect x="584" y="{y-14}" width="298" height="22" rx="4" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>')
        p.append(f'    <text x="592" y="{y+1}" font-size="10.2" fill="#0f172a">{label}</text>')
        p.append(f'    <text x="874" y="{y+1}" text-anchor="end" font-size="10" font-weight="700" fill="{col}">{v}</text>')
    p.extend(["  </g>", "</svg>"])
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    (Path(__file__).resolve().parent.parent / "diagram.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
