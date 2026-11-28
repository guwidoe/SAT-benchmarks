#!/usr/bin/env python3
"""Generate standalone SVG diagram (`diagram.svg`) for `eda-physical-design-routing`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def build_svg() -> str:
    W, H = 920, 440
    font = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="EDA Physical Design Grid Routing, Channel Routing, and Row Placement">',
        f'  <rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{font}">',
        '    <text x="28" y="34" font-size="17.5" font-weight="700" fill="#0f172a">EDA Physical Design: Grid Routing, Channel Routing &amp; Row Placement</text>',
        '    <text x="28" y="53" font-size="11.8" fill="#475569">Edge-disjoint 2D FPGA switch grids · Yoshimura–Kuh HCG+VCG tracks · Standard-cell legalization with HPWL bounds</text>',
        '    <rect x="744" y="18" width="150" height="24" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.2"/>',
        '    <text x="819" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">6 SAT · 4 UNSAT</text>',
        '    <line x1="24" y1="65" x2="896" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
        # Panel 1: 2D Grid Routing
        '    <rect x="24" y="78" width="280" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="102" font-size="12.5" font-weight="700" fill="#0f172a">1. 2D Grid Detailed Routing</text>',
        '    <text x="40" y="118" font-size="10" fill="#475569">Edge-disjoint paths + cut congestion</text>',
    ]
    # Draw 5x5 mini grid + 3 colored nets
    gx0, gy0, step = 64, 146, 48
    for i in range(5):
        p.append(f'    <line x1="{gx0}" y1="{gy0+i*step}" x2="{gx0+4*step}" y2="{gy0+i*step}" stroke="#cbd5e1" stroke-width="1.2"/>')
        p.append(f'    <line x1="{gx0+i*step}" y1="{gy0}" x2="{gx0+i*step}" y2="{gy0+4*step}" stroke="#cbd5e1" stroke-width="1.2"/>')
    p.append(f'    <polyline points="{gx0},{gy0} {gx0+2*step},{gy0} {gx0+2*step},{gy0+2*step} {gx0+4*step},{gy0+2*step}" fill="none" stroke="#2563eb" stroke-width="3.2"/>')
    p.append(f'    <polyline points="{gx0},{gy0+step} {gx0+step},{gy0+step} {gx0+step},{gy0+4*step} {gx0+3*step},{gy0+4*step}" fill="none" stroke="#16a34a" stroke-width="3.2"/>')
    p.append(f'    <polyline points="{gx0},{gy0+3*step} {gx0+3*step},{gy0+3*step} {gx0+3*step},{gy0+step} {gx0+4*step},{gy0+step}" fill="none" stroke="#dc2626" stroke-width="3.2"/>')
    for x in range(5):
        for y in range(5):
            p.append(f'    <circle cx="{gx0+x*step}" cy="{gy0+y*step}" r="3.2" fill="#475569"/>')
    p.extend([
        '    <text x="164" y="384" text-anchor="middle" font-size="10" fill="#475569">6×6, 7×7, 8×8 SAT &amp; Cut-UNSAT</text>',
        # Panel 2: Channel Routing
        '    <rect x="318" y="78" width="282" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="334" y="102" font-size="12.5" font-weight="700" fill="#0f172a">2. 2-Layer Channel Routing</text>',
        '    <text x="334" y="118" font-size="10" fill="#475569">Horizontal (HCG) + Vertical (VCG)</text>',
        '    <line x1="340" y1="152" x2="578" y2="152" stroke="#334155" stroke-width="2"/>',
        '    <line x1="340" y1="336" x2="578" y2="336" stroke="#334155" stroke-width="2"/>',
    ])
    for tr in range(5):
        ty = 182 + tr * 32
        p.append(f'    <line x1="344" y1="{ty}" x2="574" y2="{ty}" stroke="#e2e8f0" stroke-width="1" stroke-dasharray="4 3"/>')
    # Colored channel tracks
    p.append('    <line x1="360" y1="182" x2="470" y2="182" stroke="#2563eb" stroke-width="3.5"/>')
    p.append('    <line x1="360" y1="152" x2="360" y2="182" stroke="#2563eb" stroke-width="2"/>')
    p.append('    <line x1="470" y1="152" x2="470" y2="182" stroke="#2563eb" stroke-width="2"/>')
    p.append('    <line x1="400" y1="214" x2="540" y2="214" stroke="#7c3aed" stroke-width="3.5"/>')
    p.append('    <line x1="400" y1="152" x2="400" y2="214" stroke="#7c3aed" stroke-width="2"/>')
    p.append('    <line x1="540" y1="214" x2="540" y2="336" stroke="#7c3aed" stroke-width="2"/>')
    p.append('    <line x1="360" y1="246" x2="510" y2="246" stroke="#16a34a" stroke-width="3.5"/>')
    p.append('    <line x1="360" y1="246" x2="360" y2="336" stroke="#16a34a" stroke-width="2"/>')
    p.append('    <line x1="510" y1="152" x2="510" y2="246" stroke="#16a34a" stroke-width="2"/>')
    p.append('    <line x1="440" y1="278" x2="560" y2="278" stroke="#d97706" stroke-width="3.5"/>')
    p.append('    <line x1="440" y1="278" x2="440" y2="336" stroke="#d97706" stroke-width="2"/>')
    p.append('    <line x1="560" y1="278" x2="560" y2="336" stroke="#d97706" stroke-width="2"/>')
    p.extend([
        '    <text x="459" y="384" text-anchor="middle" font-size="10" fill="#475569">14-net &amp; 20-net Track Minimization</text>',
        # Panel 3: Standard-Cell Row Placement
        '    <rect x="614" y="78" width="282" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="630" y="102" font-size="12.5" font-weight="700" fill="#0f172a">3. Standard-Cell Legalization</text>',
        '    <text x="630" y="118" font-size="10" fill="#475569">Non-overlap rows + HPWL bounds</text>',
    ])
    for row_i, cells in enumerate([
        [(0, 62, "#eff6ff", "#2563eb", "C0"), (66, 62, "#f0fdf4", "#16a34a", "C1"), (134, 82, "#fef3c7", "#d97706", "C2")],
        [(0, 46, "#f5f3ff", "#7c3aed", "C3"), (50, 62, "#eff6ff", "#2563eb", "C4"), (116, 62, "#fef2f2", "#dc2626", "C5"), (182, 46, "#f0fdf4", "#16a34a", "C7")],
        [(10, 82, "#fef3c7", "#d97706", "C6"), (98, 62, "#f5f3ff", "#7c3aed", "C8"), (166, 46, "#eff6ff", "#2563eb", "C9")],
    ]):
        ry = 152 + row_i * 68
        p.append(f'    <rect x="636" y="{ry}" width="236" height="44" rx="5" fill="#ffffff" stroke="#94a3b8" stroke-width="1.2"/>')
        for cx, cw, fcol, scol, lbl in cells:
            p.append(f'    <rect x="{640+cx}" y="{ry+5}" width="{cw}" height="34" rx="4" fill="{fcol}" stroke="{scol}" stroke-width="1.3"/>')
            p.append(f'    <text x="{640+cx+cw/2:.1f}" y="{ry+26}" text-anchor="middle" font-size="10" font-weight="700" fill="#0f172a">{lbl}</text>')
    p.extend([
        '    <text x="755" y="384" text-anchor="middle" font-size="10" fill="#475569">10 Multi-Width Cells · SAT vs Tight UNSAT</text>',
        "  </g>",
        "</svg>",
    ])
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    (Path(__file__).resolve().parent.parent / "diagram.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
