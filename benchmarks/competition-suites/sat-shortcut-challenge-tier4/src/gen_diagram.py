#!/usr/bin/env python3
"""Generate standalone illustrative SVG diagram for sat-shortcut-challenge-tier4."""
from __future__ import annotations

import lzma
import re
from pathlib import Path

COL = Path(__file__).resolve().parent.parent
OUT = COL / "diagram.svg"

W, H = 920, 460
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def parse_tier4() -> dict[tuple[str, int], tuple[int, int]]:
    """Return {(family, rounds): (median_vars, median_clauses)} from cnf-orig/."""
    pat = re.compile(r"sha256_r(\d+)_(free64|free512)_s(\d+)")
    stats: dict[tuple[str, int], list[tuple[int, int]]] = {}
    cnf_dir = COL / "cnf-orig"
    if cnf_dir.is_dir():
        for p in sorted(cnf_dir.glob("*.cnf.xz")):
            m = pat.match(p.name.replace(".cnf.xz", ""))
            if not m:
                continue
            r = int(m.group(1))
            fam = m.group(2)
            with lzma.open(p, "rt", errors="replace") as f:
                for line in f:
                    if line.startswith("p cnf"):
                        parts = line.split()
                        stats.setdefault((fam, r), []).append((int(parts[2]), int(parts[3])))
                        break
    out: dict[tuple[str, int], tuple[int, int]] = {}
    for k, vals in stats.items():
        vals.sort()
        out[k] = vals[len(vals) // 2]
    return out


def parse_kissat_baseline() -> dict[tuple[str, int, int], tuple[str, float]]:
    """Parse upstream results/tier4-kissat.tsv if present."""
    pat = re.compile(r"sha256_r(\d+)_(free64|free512)_s(\d+)")
    res: dict[tuple[str, int, int], tuple[str, float]] = {}
    tsv = COL / "results" / "tier4-kissat.tsv"
    if tsv.exists():
        for line in tsv.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) < 5:
                continue
            m = pat.match(parts[0].strip())
            if m:
                res[(m.group(2), int(m.group(1)), int(m.group(3)))] = (
                    parts[3].strip().upper(),
                    float(parts[4]),
                )
    return res


def main() -> None:
    dims = parse_tier4()
    kres = parse_kissat_baseline()

    s: list[str] = []
    a = s.append

    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="SAT Shortcut Challenge Tier 4 reduced-round SHA-256 preimage suite">')
    a(f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="1.5"/>')
    a(f'<g font-family="{FONT}">')

    # Header
    a('<text x="26" y="34" font-size="18" font-weight="700" fill="#0f172a">SAT Shortcut Challenge — Tier 4 Reduced-Round SHA-256 Preimages</text>')
    a('<text x="26" y="54" font-size="12" fill="#475569">24 planted-message CNFs by Keith Adler · free64 (r13–16, ≥2⁶³ sweep) &amp; free512 (r17–20, 2²⁵⁶ sweep) · 100% SAT</text>')
    a('<line x1="24" y1="66" x2="896" y2="66" stroke="#e2e8f0" stroke-width="1"/>')

    # Left Panel: 8 x 3 Instance Ladder Matrix
    lx, ly, lw, lh = 24, 78, 520, 360
    a(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    a(f'<text x="{lx+16}" y="{ly+23}" font-size="13" font-weight="700" fill="#0f172a">24-Instance Scaling Grid (3 Seeds × 8 Round Tiers)</text>')
    a(f'<text x="{lx+16}" y="{ly+38}" font-size="10.2" fill="#475569">Dimensions parsed from cnf-orig/ · Kissat 4.0.4 (300 s M3) baseline boundary shown</text>')

    gx0 = lx + 186
    col_w = 104
    hy = ly + 58
    a(f'<text x="{lx+16}" y="{hy}" font-size="10" font-weight="700" fill="#475569">Tier (Vars / Clauses)</text>')
    for si, sd in enumerate((1, 2, 3)):
        a(f'<text x="{gx0 + si*col_w + 48}" y="{hy}" text-anchor="middle" font-family="{MONO}" font-size="10.2" font-weight="700" fill="#1e293b">seed {sd}</text>')
    a(f'<line x1="{lx+14}" y1="{hy+6}" x2="{lx+lw-14}" y2="{hy+6}" stroke="#cbd5e1" stroke-width="1"/>')

    rows = [
        ("free64", 13), ("free64", 14), ("free64", 15), ("free64", 16),
        ("free512", 17), ("free512", 18), ("free512", 19), ("free512", 20),
    ]
    row_h = 33
    for ri, (fam, r) in enumerate(rows):
        extra = 8 if ri >= 4 else 0
        yy = hy + 13 + ri * row_h + extra
        if ri == 4:
            a(f'<line x1="{lx+14}" y1="{yy-5}" x2="{lx+lw-14}" y2="{yy-5}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="4,3"/>')
        nv, nc = dims.get((fam, r), (0, 0))
        tag = f"r{r} {fam}"
        a(f'<text x="{lx+16}" y="{yy+12}" font-family="{MONO}" font-size="10.5" font-weight="700" fill="#0f172a">{tag}</text>')
        a(f'<text x="{lx+16}" y="{yy+24}" font-family="{MONO}" font-size="8.8" fill="#64748b">{nv:,}v / {nc:,}c</text>')

        for si, sd in enumerate((1, 2, 3)):
            cx = gx0 + si * col_w
            st, sec = kres.get((fam, r, sd), ("SAT" if r <= 18 else "TIMEOUT", 0.0))
            if st == "SAT":
                if sec < 2.0:
                    bg, strk, tc = "#ecfdf5", "#059669", "#047857"
                else:
                    bg, strk, tc = "#eff6ff", "#2563eb", "#1d4ed8"
                lbl = f"SAT ({sec:.2f}s)" if sec < 100 else f"SAT ({sec:.0f}s)"
            else:
                bg, strk, tc = "#fffbeb", "#d97706", "#b45309"
                lbl = "Kissat &gt;300s"
            a(f'<rect x="{cx}" y="{yy+2}" width="96" height="24" rx="5" fill="{bg}" stroke="{strk}" stroke-width="1.1"/>')
            a(f'<text x="{cx+48}" y="{yy+17}" text-anchor="middle" font-family="{MONO}" font-size="9.0" font-weight="700" fill="{tc}">{lbl}</text>')

    # Legend at bottom of left panel
    lby = ly + 345
    a(f'<rect x="{lx+16}" y="{lby-9}" width="11" height="11" rx="2" fill="#ecfdf5" stroke="#059669" stroke-width="1"/>')
    a(f'<text x="{lx+31}" y="{lby}" font-size="9.5" fill="#334155">Fast CDCL (&lt;2s)</text>')
    a(f'<rect x="{lx+138}" y="{lby-9}" width="11" height="11" rx="2" fill="#eff6ff" stroke="#2563eb" stroke-width="1"/>')
    a(f'<text x="{lx+153}" y="{lby}" font-size="9.5" fill="#334155">Hard r18 (6–201s)</text>')
    a(f'<rect x="{lx+274}" y="{lby-9}" width="11" height="11" rx="2" fill="#fffbeb" stroke="#d97706" stroke-width="1"/>')
    a(f'<text x="{lx+289}" y="{lby}" font-size="9.5" fill="#334155">Stretch Goal r19–20 (&gt;300s)</text>')

    # Right Top Panel: Why Brute-Force Enumeration Fails
    rx, ry, rw, rh1 = 558, 78, 338, 174
    a(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh1}" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    a(f'<text x="{rx+14}" y="{ry+23}" font-size="12.5" font-weight="700" fill="#0f172a">Anti-Enumeration Design</text>')
    a(f'<text x="{rx+14}" y="{ry+38}" font-size="10" fill="#475569">Full 256-bit digest fixed; planted witness guaranteed</text>')

    # Card 1: free64
    a(f'<rect x="{rx+14}" y="{ry+48}" width="{rw-28}" height="52" rx="7" fill="#eef2ff" stroke="#4f46e5" stroke-width="1.1"/>')
    a(f'<text x="{rx+24}" y="{ry+66}" font-size="10.8" font-weight="700" fill="#3730a3">free64 (r13–r16 · 64 scattered free bits)</text>')
    a(f'<text x="{rx+24}" y="{ry+81}" font-size="9.5" fill="#312e81">Enumeration: ~2⁶³ hashes (~9,700 CPU-years @ 30M/s)</text>')
    a(f'<text x="{rx+24}" y="{ry+94}" font-size="9.5" fill="#312e81">Circuit SAT reasoning: ~0.1–1.2 s (unique preimage)</text>')

    # Card 2: free512
    a(f'<rect x="{rx+14}" y="{ry+108}" width="{rw-28}" height="54" rx="7" fill="#fef2f2" stroke="#dc2626" stroke-width="1.1"/>')
    a(f'<text x="{rx+24}" y="{ry+126}" font-size="10.8" font-weight="700" fill="#991b1b">free512 (r17–r20 · all 512 message bits free)</text>')
    a(f'<text x="{rx+24}" y="{ry+141}" font-size="9.5" fill="#7f1d1d">Random hit prob: 2⁻²⁵⁶ · r ≥ 17 activates W[t] schedule</text>')
    a(f'<text x="{rx+24}" y="{ry+154}" font-size="9.5" fill="#7f1d1d">r17–18 tractable; r19–20 open 300 s stretch frontier</text>')

    # Right Bottom Panel: SHA-256 Round & Message Schedule Coupling
    ry2, rh2 = 264, 174
    a(f'<rect x="{rx}" y="{ry2}" width="{rw}" height="{rh2}" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    a(f'<text x="{rx+14}" y="{ry2+23}" font-size="12.5" font-weight="700" fill="#0f172a">SHA-256 Algebraic &amp; Circuit Structure</text>')
    a(f'<text x="{rx+14}" y="{ry2+38}" font-size="10" fill="#475569">Modular 32-bit adders + Σ₀/Σ₁/σ₀/σ₁ XOR networks</text>')

    boxes = [
        ("W[0..15]", "512-bit msg\nvars 1..512", "#ecfdf5", "#059669", "#065f46"),
        ("W[16..r-1]", "σ₀, σ₁ + mod\ncouples r≥17", "#fffbeb", "#d97706", "#92400e"),
        ("Rounds 0..r-1", "Ch, Maj, Σ₀, Σ₁\n3.5k–6.4k XORs", "#eff6ff", "#2563eb", "#1e40af"),
        ("256b Digest", "H₀..H₇ fixed\ntier4_check.py", "#fdf2f8", "#db2777", "#9d174d"),
    ]
    bx = rx + 14
    bw = 72
    gap = 7
    for idx, (title, body, bg, strk, tc) in enumerate(boxes):
        xx = bx + idx * (bw + gap)
        a(f'<rect x="{xx}" y="{ry2+50}" width="{bw}" height="68" rx="6" fill="{bg}" stroke="{strk}" stroke-width="1.1"/>')
        a(f'<text x="{xx+bw/2:.1f}" y="{ry2+67}" text-anchor="middle" font-family="{MONO}" font-size="8.6" font-weight="700" fill="{tc}">{title}</text>')
        lines = body.split("\n")
        a(f'<text x="{xx+bw/2:.1f}" y="{ry2+85}" text-anchor="middle" font-size="8.2" fill="#334155">{lines[0]}</text>')
        a(f'<text x="{xx+bw/2:.1f}" y="{ry2+99}" text-anchor="middle" font-size="8.2" fill="#334155">{lines[1]}</text>')
        if idx < 3:
            ax = xx + bw + 1
            a(f'<line x1="{ax}" y1="{ry2+84}" x2="{ax+gap-2}" y2="{ry2+84}" stroke="#64748b" stroke-width="1.4"/>')

    a(f'<text x="{rx+14}" y="{ry2+139}" font-size="9.5" fill="#334155"><tspan font-weight="700">Verification:</tspan> decode vars 1..512 → Python SHA-256 (r rounds)</text>')
    a(f'<text x="{rx+14}" y="{ry2+155}" font-size="9.5" fill="#334155"><tspan font-weight="700">Credit:</tspan> Keith Adler · github.com/keithadler/sat-shortcut-challenge</text>')

    a("</g>")
    a("</svg>")
    OUT.write_text("\n".join(s) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
