#!/usr/bin/env python3
"""Generate standalone SVG diagram (`diagram.svg`) for `eda-equivalence-checking`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def build_svg() -> str:
    W, H = 920, 440
    font = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="EDA Combinational and Sequential Equivalence Checking Miter">',
        "  <defs>",
        '    <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#2563eb"/></marker>',
        '    <marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#7c3aed"/></marker>',
        '    <marker id="arr-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#dc2626"/></marker>',
        "  </defs>",
        f'  <rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{font}">',
        '    <text x="28" y="34" font-size="17.5" font-weight="700" fill="#0f172a">EDA Equivalence Checking: Combinational (CEC) &amp; Sequential (SEC) Miters</text>',
        '    <text x="28" y="53" font-size="11.8" fill="#475569">Brent–Kung vs Sklansky · Carry-Select vs CLA · Booth Radix-4 vs Dadda · Resource-Shared ALU · Retimed MAC</text>',
        '    <rect x="744" y="18" width="150" height="24" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.2"/>',
        '    <text x="819" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">4 SAT · 6 UNSAT</text>',
        '    <line x1="24" y1="65" x2="896" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
        # Left panel: CEC/SEC Miter
        '    <rect x="24" y="78" width="540" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="102" font-size="13" font-weight="700" fill="#0f172a">RTL vs. Synthesized / Retimed Miter Architecture</text>',
        '    <rect x="44" y="192" width="76" height="92" rx="8" fill="#ffffff" stroke="#334155" stroke-width="1.5"/>',
        '    <text x="82" y="224" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Primary</text>',
        '    <text x="82" y="240" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Inputs</text>',
        f'    <text x="82" y="264" text-anchor="middle" font-family="{mono}" font-size="9.5" fill="#2563eb">x, y, op</text>',
        '    <path d="M120 218 L142 218 L142 168 L168 168" fill="none" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-b)"/>',
        '    <path d="M120 258 L142 258 L142 308 L168 308" fill="none" stroke="#7c3aed" stroke-width="2" marker-end="url(#arr-p)"/>',
        '    <rect x="170" y="124" width="212" height="90" rx="9" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>',
        '    <text x="276" y="150" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">Golden Spec (RTL)</text>',
        '    <text x="276" y="170" text-anchor="middle" font-size="10" fill="#475569">Brent–Kung / Carry-Select</text>',
        '    <text x="276" y="186" text-anchor="middle" font-size="10" fill="#475569">Dadda Mult / Behavioral ALU</text>',
        '    <text x="276" y="202" text-anchor="middle" font-size="10" fill="#475569">Unretimed MAC Pipeline</text>',
        '    <rect x="170" y="264" width="212" height="90" rx="9" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>',
        '    <text x="276" y="290" text-anchor="middle" font-size="12" font-weight="700" fill="#6d28d9">Optimized / Buggy Netlist</text>',
        '    <text x="276" y="310" text-anchor="middle" font-size="10" fill="#475569">Sklansky / Hierarchical CLA</text>',
        '    <text x="276" y="326" text-anchor="middle" font-size="10" fill="#475569">Radix-4 Booth / Shared ALU</text>',
        '    <text x="276" y="342" text-anchor="middle" font-size="10" fill="#475569">Retimed Register-Balanced MAC</text>',
        '    <path d="M382 168 L412 168 L412 224 L430 224" fill="none" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-b)"/>',
        '    <path d="M382 308 L412 308 L412 252 L430 252" fill="none" stroke="#7c3aed" stroke-width="2" marker-end="url(#arr-p)"/>',
        '    <rect x="432" y="196" width="112" height="84" rx="9" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>',
        '    <text x="488" y="222" text-anchor="middle" font-size="12" font-weight="700" fill="#b91c1c">Miter ⋁(A⊕B)</text>',
        '    <text x="488" y="242" text-anchor="middle" font-size="10" font-weight="700" fill="#15803d">UNSAT ⇒ A ≡ B</text>',
        '    <text x="488" y="260" text-anchor="middle" font-size="10" font-weight="700" fill="#dc2626">SAT ⇒ Bug Vector</text>',
        '    <text x="294" y="396" text-anchor="middle" font-size="10.2" fill="#475569">Divergent Booth vs Dadda partial-product trees defeat naive structural hashing</text>',
        # Right panel: Suite Breakdown
        '    <rect x="580" y="78" width="316" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="596" y="102" font-size="13" font-weight="700" fill="#0f172a">10 Benchmark Instances</text>',
    ]
    rows = [
        ("32b Brent–Kung vs Sklansky", "UNSAT", "#15803d"),
        ("24b Carry-Select vs CLA", "UNSAT", "#15803d"),
        ("24b Carry-Select vs Buggy CLA", "SAT", "#dc2626"),
        ("8×8 Booth Radix-4 vs Dadda", "UNSAT", "#15803d"),
        ("10×10 Booth Radix-4 vs Dadda", "UNSAT", "#15803d"),
        ("8×8 Booth Sign-Extension Bug", "SAT", "#dc2626"),
        ("16b Multi-Op RTL vs Shared ALU", "UNSAT", "#15803d"),
        ("16b Shared ALU SUB/SLT Bug", "SAT", "#dc2626"),
        ("4-Cycle Retimed 8b MAC (SEC)", "UNSAT", "#15803d"),
        ("6-Cycle Mis-Retimed MAC (SEC)", "SAT", "#dc2626"),
    ]
    for idx, (label, v, col) in enumerate(rows):
        y = 128 + idx * 28
        p.append(f'    <rect x="594" y="{y-14}" width="288" height="22" rx="4" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>')
        p.append(f'    <text x="602" y="{y+1}" font-size="10.2" fill="#0f172a">{label}</text>')
        p.append(f'    <text x="874" y="{y+1}" text-anchor="end" font-size="10" font-weight="700" fill="{col}">{v}</text>')
    p.extend(["  </g>", "</svg>"])
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    (Path(__file__).resolve().parent.parent / "diagram.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
