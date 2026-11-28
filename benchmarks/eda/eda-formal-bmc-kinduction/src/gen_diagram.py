#!/usr/bin/env python3
"""Generate standalone SVG diagram (`diagram.svg`) for `eda-formal-bmc-kinduction`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def build_svg() -> str:
    W, H = 920, 440
    font = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="EDA Formal Verification BMC and k-Induction Architecture">',
        "  <defs>",
        '    <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#2563eb"/></marker>',
        '    <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#16a34a"/></marker>',
        '    <marker id="arr-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#dc2626"/></marker>',
        "  </defs>",
        f'  <rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>',
        f'  <g font-family="{font}">',
        '    <text x="28" y="34" font-size="17.5" font-weight="700" fill="#0f172a">EDA Formal Verification: Bounded Model Checking &amp; k-Induction</text>',
        '    <text x="28" y="53" font-size="11.8" fill="#475569">Sequential RTL unrolling (16-bit Pipelined ALU, Circular FIFO, 8-Master Bus Arbiter) into combinational AIGER 1.9</text>',
        '    <rect x="744" y="18" width="150" height="24" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.2"/>',
        '    <text x="819" y="34" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">4 SAT · 4 UNSAT</text>',
        '    <line x1="24" y1="65" x2="896" y2="65" stroke="#e2e8f0" stroke-width="1"/>',
        # Top panel: BMC
        '    <rect x="24" y="78" width="872" height="162" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="100" font-size="13" font-weight="700" fill="#0f172a">1. Bounded Model Checking (BMC — Bug Hunting, SAT Counterexample Trace)</text>',
        '    <text x="40" y="116" font-size="10.4" fill="#475569">Start from Reset State I(s₀), unroll transition relation T(sₜ, iₜ, sₜ₊₁) for k cycles, assert ⋁ ¬P(sₜ)</text>',
    ]
    # Unrolled BMC frames
    for idx, lbl in enumerate(["t = 0", "t = 1", "t = 2", "...", "t = k-1"]):
        x = 128 + idx * 134
        fill = "#eff6ff" if lbl != "..." else "#f1f5f9"
        stroke = "#2563eb" if lbl != "..." else "#94a3b8"
        p.append(f'    <rect x="{x}" y="132" width="102" height="58" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        p.append(f'    <text x="{x+51}" y="155" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">{lbl}</text>')
        if lbl != "...":
            p.append(f'    <text x="{x+51}" y="172" text-anchor="middle" font-family="{mono}" font-size="9.5" fill="#1d4ed8">T(s, in)</text>')
            p.append(f'    <line x1="{x+51}" y1="190" x2="{x+51}" y2="210" stroke="#dc2626" stroke-width="1.4" marker-end="url(#arr-r)"/>')
        if idx < 4:
            p.append(f'    <line x1="{x+102}" y1="161" x2="{x+132}" y2="161" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-b)"/>')
    p.extend([
        '    <rect x="40" y="141" width="66" height="40" rx="6" fill="#fef3c7" stroke="#d97706" stroke-width="1.4"/>',
        '    <text x="73" y="165" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400e">Init s₀</text>',
        '    <line x1="106" y1="161" x2="126" y2="161" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-b)"/>',
        '    <rect x="128" y="212" width="640" height="20" rx="5" fill="#fef2f2" stroke="#dc2626" stroke-width="1.2"/>',
        '    <text x="448" y="226" text-anchor="middle" font-size="10.2" font-weight="700" fill="#b91c1c">Bug Monitor: ⋁ₜ ¬Property(sₜ) = 1  (SAT yields concrete failing clock trace!)</text>',
        '    <rect x="786" y="138" width="96" height="52" rx="7" fill="#fef2f2" stroke="#dc2626" stroke-width="1.4"/>',
        '    <text x="834" y="160" text-anchor="middle" font-size="11" font-weight="700" fill="#b91c1c">SAT Bug</text>',
        '    <text x="834" y="177" text-anchor="middle" font-size="9.2" fill="#7f1d1d">Bypass / FIFO</text>',
        # Bottom panel: k-Induction
        '    <rect x="24" y="254" width="872" height="162" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>',
        '    <text x="40" y="276" font-size="13" font-weight="700" fill="#0f172a">2. k-Induction Safety Proof (Unbounded Invariant Verification, UNSAT)</text>',
        '    <text x="40" y="292" font-size="10.4" fill="#475569">Start from arbitrary symbolic state s₀; assume P(s₀) ∧ … ∧ P(sₖ₋₁) and assert ¬P(sₖ) — UNSAT proves ∀t P(sₜ)</text>',
        '    <rect x="40" y="317" width="66" height="40" rx="6" fill="#ede9fe" stroke="#7c3aed" stroke-width="1.4"/>',
        '    <text x="73" y="341" text-anchor="middle" font-size="10.5" font-weight="700" fill="#5b21b6">Any s₀</text>',
        '    <line x1="106" y1="337" x2="126" y2="337" stroke="#16a34a" stroke-width="1.8" marker-end="url(#arr-g)"/>',
    ])
    for idx, (lbl, badge, col) in enumerate([
        ("Frame 0", "Assume P(s₀)", "#16a34a"),
        ("Frame 1", "Assume P(s₁)", "#16a34a"),
        ("...", "Assume …", "#64748b"),
        ("Frame k-1", "Assume P(sₖ₋₁)", "#16a34a"),
        ("Frame k", "Assert ¬P(sₖ)", "#dc2626"),
    ]):
        x = 128 + idx * 134
        fill = "#f0fdf4" if col == "#16a34a" else ("#fef2f2" if col == "#dc2626" else "#f1f5f9")
        p.append(f'    <rect x="{x}" y="308" width="106" height="62" rx="7" fill="{fill}" stroke="{col}" stroke-width="1.4"/>')
        p.append(f'    <text x="{x+53}" y="330" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">{lbl}</text>')
        p.append(f'    <text x="{x+53}" y="352" text-anchor="middle" font-size="9.5" font-weight="700" fill="{col}">{badge}</text>')
        if idx < 4:
            p.append(f'    <line x1="{x+106}" y1="339" x2="{x+132}" y2="339" stroke="#16a34a" stroke-width="1.8" marker-end="url(#arr-g)"/>')
    p.extend([
        '    <rect x="786" y="313" width="96" height="52" rx="7" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>',
        '    <text x="834" y="335" text-anchor="middle" font-size="11" font-weight="700" fill="#15803d">UNSAT</text>',
        '    <text x="834" y="352" text-anchor="middle" font-size="9.2" fill="#166534">Safe ∀t ≥ 0</text>',
        '    <text x="460" y="399" text-anchor="middle" font-size="10.2" fill="#475569">4 Formats: aig-orig/*.aig.xz · cnf-converted/*.cnf.xz · xcnf-converted/*.xcnf.xz · anf-converted/*.anf.xz</text>',
        "  </g>",
        "</svg>",
    ])
    return "\n".join(p) + "\n"


def main() -> None:
    svg = build_svg()
    ET.fromstring(svg)
    out = Path(__file__).resolve().parent.parent / "diagram.svg"
    out.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
