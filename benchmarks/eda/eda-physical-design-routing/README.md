# EDA Physical Design: Detailed Routing, Channel Routing & Placement Legalization (`eda-physical-design-routing`)

![EDA physical design SAT benchmarks for 2D Manhattan grid detailed routing, 2-layer HCG+VCG channel routing, and standard-cell row placement legalization](diagram.svg)

*Figure: Combinatorial Physical Design SAT formulations spanning 2D edge-disjoint Manhattan grid detailed routing, 2-layer Yoshimura–Kuh / Nam–Sakallah Horizontal + Vertical Constraint Graph (HCG + VCG) channel routing, and standard-cell 2D row placement legalization with HPWL wirelength bounds. Regenerated via [`src/gen_diagram.py`](src/gen_diagram.py).*

## Provenance & Credit

- **Author:** Luke Hutchison ([`lukehutch`](https://github.com/lukehutch))
- **License:** MIT License ([`../../../LICENSE`](../../../LICENSE))

## Problem Description

Combinatorial **Physical Design & Routing** SAT encodings capturing placement legalization, FPGA/ASIC detailed routing, and two-layer channel track assignment (Nam, Sakallah, & Rutenbar, IEEE TCAD 2002):

- **2D Manhattan Grid Detailed Routing (5 instances):** Edge-disjoint multi-net routing on $6\times 6$, $7\times 7$, and $8\times 8$ switch grids with exact terminal degree-1 / interior degree-$0$-or-$2$ flow constraints, pairwise edge capacity-1 mutexes, and Sinz sequential wirelength bounds (`pd_grid_route_6x6_8nets_sat`, `pd_grid_route_7x7_10nets_sat`, `pd_grid_route_8x8_12nets_sat` SAT; plus cut-congested `pd_grid_route_6x6_congest_unsat` and `pd_grid_route_7x7_congest_unsat` UNSAT where $N+1$ nets cross an $N$-edge vertical cut).
- **2-Layer HCG + VCG Channel Routing (3 instances):** Exact dogleg-free track assignment combining Horizontal Constraint Graph (interval-overlap non-sharing) and acyclic Vertical Constraint Graph ($u \to v \implies \mathrm{track}(u) < \mathrm{track}(v)$). The 14-net channel has density 5 with 12 VCG edges forcing an exact VCG-coupled optimum of **$T^{\ast} = 6$ tracks** (`pd_channel_14nets_6trk_sat` SAT vs. `pd_channel_14nets_5trk_unsat` UNSAT); the 20-net channel has density 6 with 20 VCG edges forcing **$T^{\ast} = 8$ tracks** (`pd_channel_20nets_8trk_sat` SAT).
- **Standard-Cell 2D Row Placement Legalization (2 instances):** Places 10 variable-width standard cells (total width 29) across 3 rows of 11 sites with exact site non-overlap and per-net half-perimeter wirelength (HPWL) Manhattan distance limits (`pd_place_10cells_sat` SAT vs. over-tight clique proximity `pd_place_10cells_tight_unsat` UNSAT).

- **Origin:** **Original** Python generator ([`src/generate.py`](src/generate.py), zero external dependencies, MIT [`../../../LICENSE`](../../../LICENSE)).

## Corpus & Data Sizes

### Directory Layout & Regeneration

- `cnf-orig/` — Original native **DIMACS `.cnf.xz`** formulas (`173.9 KB`, generated via `python3 src/generate.py`).
- `xcnf-converted/` — Native-XOR **[CryptoMiniSat](https://github.com/msoos/cryptominisat) `.xcnf.xz`** conversions (`171.0 KB`).
- `aig-converted/` — Exact combinational **Binary AIGER 1.9 `.aig.xz`** conversions (`281.0 KB`).
- `anf-converted/` — Lossless linear-size **DIMACS-ANF `.anf.xz`** conversions (`261.2 KB`, degree $\le 3$, generated via [`../../../src/to_anf.py`](../../../src/to_anf.py)).
- **[`expected.tsv`](expected.tsv)** — Ground-truth verdict manifest for all 10 instances (**6 SAT / 4 UNSAT**).
- `src/` — Standalone generator [`src/generate.py`](src/generate.py) and SVG diagram script [`src/gen_diagram.py`](src/gen_diagram.py).

### Problem Parameters & Data Sizes

| Instance | Physical Design Problem | Verdict | CNF Vars | CNF Clauses | `.cnf.xz` | `.xcnf.xz` | AIG ANDs | `.aig.xz` | `.anf.xz` |
|---|---|:---:|---:|---:|---:|---:|---:|---:|---:|
| `pd_channel_14nets_5trk_unsat` | 14-net HCG+VCG channel (5 tracks, $T^{\ast}=6$) | UNSAT | 70 | 454 | 0.9 KB | 0.9 KB | 889 | 1.1 KB | 1.2 KB |
| `pd_channel_14nets_6trk_sat` | 14-net HCG+VCG channel (6 tracks, $T^{\ast}=6$) | SAT | 84 | 620 | 1.1 KB | 1.1 KB | 1,223 | 1.4 KB | 1.5 KB |
| `pd_channel_20nets_8trk_sat` | 20-net HCG+VCG channel (8 tracks, $T^{\ast}=8$) | SAT | 160 | 1,676 | 2.5 KB | 2.5 KB | 3,311 | 2.9 KB | 3.0 KB |
| `pd_grid_route_6x6_8nets_sat` | 6×6 grid detailed routing (8 nets) | SAT | 3,961 | 10,652 | 16.7 KB | 16.5 KB | 25,948 | 27.3 KB | 26.6 KB |
| `pd_grid_route_6x6_congest_unsat` | 6×6 congested cut routing (7 nets / cut 6) | UNSAT | 4,314 | 10,793 | 15.7 KB | 16.4 KB | 26,476 | 27.9 KB | 25.4 KB |
| `pd_grid_route_7x7_10nets_sat` | 7×7 grid detailed routing (10 nets) | SAT | 8,061 | 21,838 | 31.0 KB | 30.1 KB | 53,129 | 46.9 KB | 48.8 KB |
| `pd_grid_route_7x7_congest_unsat` | 7×7 congested cut routing (8 nets / cut 7) | UNSAT | 7,810 | 19,508 | 28.1 KB | 27.0 KB | 47,927 | 41.0 KB | 44.5 KB |
| `pd_grid_route_8x8_12nets_sat` | 8×8 grid detailed routing (12 nets) | SAT | 11,667 | 33,972 | 50.8 KB | 50.6 KB | 82,139 | 69.4 KB | 79.2 KB |
| `pd_place_10cells_sat` | 10-cell 3×11 row legalization + HPWL | SAT | 273 | 17,132 | 12.4 KB | 12.3 KB | 29,451 | 30.0 KB | 14.9 KB |
| `pd_place_10cells_tight_unsat` | 10-cell 3×11 row legalization (tight HPWL) | UNSAT | 273 | 20,604 | 14.8 KB | 13.4 KB | 36,395 | 33.0 KB | 16.1 KB |

## Benchmark Results

Evaluated on an AMD Ryzen 9 5950X (Linux, 1 dedicated physical core per job, identical uncompressed flat `.cnf` inputs for all CNF solvers and `.xcnf` for CryptoMiniSat 5.18.0 XCNF, $T_{\max} = 60\text{ s}$, PAR-2 penalty $120{,}000\text{ ms}$, 0 verdict disagreements, 100% SAT models raw-CNF verified):

| Instance | Verdict | Frobenius 1C | [CaDiCaL](https://github.com/arminbiere/cadical) 3.1.0 | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (CNF) | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (XCNF) | [dense-solver](https://github.com/libdense/dense-solver) 0.0.4 | [Kissat](https://github.com/arminbiere/kissat) 4.0.4 |
|---|:---:|---:|---:|---:|---:|---:|---:|
| `pd_channel_14nets_5trk_unsat` | UNSAT | 11.50 ms | 17.23 ms | 31.53 ms | 31.03 ms | 11.55 ms | **11.19 ms** |
| `pd_channel_14nets_6trk_sat` | SAT | **10.71 ms** | 10.89 ms | 21.13 ms | 20.90 ms | 10.99 ms | 10.80 ms |
| `pd_channel_20nets_8trk_sat` | SAT | 10.74 ms | **10.63 ms** | 23.28 ms | 20.89 ms | 10.69 ms | 10.72 ms |
| `pd_grid_route_6x6_8nets_sat` | SAT | 17.51 ms | **11.07 ms** | 699.33 ms | 532.45 ms | 33.11 ms | 51.44 ms |
| `pd_grid_route_6x6_congest_unsat` | UNSAT | 16.30 ms | **10.78 ms** | 194.02 ms | 295.00 ms | 30.88 ms | 20.71 ms |
| `pd_grid_route_7x7_10nets_sat` | SAT | 22.48 ms | **20.80 ms** | 1,217.95 ms | 852.52 ms | 91.85 ms | 92.21 ms |
| `pd_grid_route_7x7_congest_unsat` | UNSAT | **10.77 ms** | 21.45 ms | 416.63 ms | 555.07 ms | 81.28 ms | 31.18 ms |
| `pd_grid_route_8x8_12nets_sat` | SAT | **41.42 ms** | 262.25 ms | 1,249.19 ms | 1,243.14 ms | 163.16 ms | 99.59 ms |
| `pd_place_10cells_sat` | SAT | 21.80 ms | 39.92 ms | 635.57 ms | 484.89 ms | **10.79 ms** | 12.93 ms |
| `pd_place_10cells_tight_unsat` | UNSAT | **10.76 ms** | 31.60 ms | 627.48 ms | 1,202.99 ms | 20.89 ms | 71.32 ms |
| **Solved ($T_{\max}=60\text{ s}$)** | — | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* |
| **Total PAR-2** | — | **173.99 ms**<br>*(fastest)* | 436.61 ms<br>*(2.51x slower)* | 5,116.10 ms<br>*(29.40x slower)* | 5,238.88 ms<br>*(30.11x slower)* | 465.19 ms<br>*(2.67x slower)* | 412.11 ms<br>*(2.37x slower)* |

*(Frobenius 1C ranks #1 overall by `2.37x–30.11x` PAR-2 across all five external configurations; on `.xcnf` and `.aig`, Frobenius 1C sweeps 10/10 in `148.39 ms` and `208.90 ms`, respectively.)*

<!-- BEGIN_STRUCTURAL_ANALYSIS -->
## Phase-Transition & Structural Analysis

*Auto-generated by [`../../../src/analyze_benchmarks.py`](../../../src/analyze_benchmarks.py). Position relative to the critical phase transition is measured by $\rho_{\mathrm{crit}} = \frac{1}{n}\sum_k m_k / \alpha_c(k)$ (exact $\alpha/\alpha_c(k)$ for pure $k$-SAT; effective critical threshold $\alpha_c^{\mathrm{eff}} = \alpha/\rho_{\mathrm{crit}}$; `Under` $<0.90\times$, `Near-crit` $0.90\text{--}1.10\times$, `Over` $>1.10\times$), alongside Gent–Walsh annealed constrainedness $\kappa = -\frac{1}{n}\sum_i \log_2(1-2^{-k_i})$ (AAAI 1996), clause-length profile ($\bar{k}$, `%Bin`, `%Horn`), variable-degree CV ($\sigma_d/\bar{d}$, uniformity vs. hub skew), and extracted native XOR parity clauses.*

| Instance | Active $n$ | Clauses $m$ | $\alpha=m/n$ | $\alpha_c^{\mathrm{eff}}$ | $\rho_{\mathrm{crit}}$ (Regime) | $\kappa$ | $\bar{k}$ ($k_{\max}$) | Bin% | Horn% | Pos% | Deg CV | XORs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `pd_channel_14nets_5trk_unsat` | 70 | 454 | 6.49 | 1.03 | **6.30x** (Over) | 2.62 | 2.09 (5) | 97% | 97% | 7% | 0.33 | 0 |
| `pd_channel_14nets_6trk_sat` | 84 | 620 | 7.38 | 1.02 | **7.22x** (Over) | 3.00 | 2.09 (6) | 98% | 98% | 6% | 0.33 | 0 |
| `pd_channel_20nets_8trk_sat` | 160 | 1,676 | 10.47 | 1.01 | **10.4x** (Over) | 4.30 | 2.07 (8) | 99% | 99% | 5% | 0.27 | 0 |
| `pd_grid_route_6x6_8nets_sat` | 3,961 | 10,652 | 2.69 | 1.48 | **1.81x** (Over) | 0.86 | 2.46 (4) | 58% | 92% | 35% | 1.10 | 0 |
| `pd_grid_route_6x6_congest_unsat` | 4,314 | 10,793 | 2.50 | 1.52 | **1.65x** (Over) | 0.79 | 2.47 (4) | 56% | 93% | 36% | 1.12 | 0 |
| `pd_grid_route_7x7_10nets_sat` | 8,061 | 21,838 | 2.71 | 1.48 | **1.83x** (Over) | 0.87 | 2.46 (4) | 58% | 93% | 34% | 1.20 | 0 |
| `pd_grid_route_7x7_congest_unsat` | 7,810 | 19,508 | 2.50 | 1.52 | **1.64x** (Over) | 0.79 | 2.48 (4) | 56% | 94% | 36% | 1.19 | 0 |
| `pd_grid_route_8x8_12nets_sat` | 11,667 | 33,972 | 2.91 | 1.45 | **2.01x** (Over) | 0.94 | 2.44 (4) | 60% | 93% | 33% | 1.23 | 0 |
| `pd_place_10cells_sat` | 273 | 17,132 | 62.75 | 1.00 | **62.7x** (Over) | 26.03 | 2.01 (30) | 100% | 100% | 1% | 0.13 | 0 |
| `pd_place_10cells_tight_unsat` | 273 | 20,604 | 75.47 | 1.00 | **75.4x** (Over) | 31.31 | 2.01 (30) | 100% | 100% | 1% | 0.21 | 0 |

**Collection Phase-Transition Summary (10 instances, 4 formats: 10 CNF / 10 AIG / 10 XCNF / 10 ANF):** median $\rho_{\mathrm{crit}} = 4.15\times$ (range `1.64x–75.4x`), median $\kappa = 1.78$, regime split **0 Under / 0 Near-critical / 10 Over**, total extracted native XOR parity clauses = **0**, total ANF equations = **142,324**.
<!-- END_STRUCTURAL_ANALYSIS -->

## References

- G.-J. Nam, K. A. Sakallah, and R. A. Rutenbar, *A New FPGA Detailed Routing Approach via Search-Based Boolean Satisfiability*, IEEE Trans. Computer-Aided Design 21(6):674–684, 2002.
- T. Yoshimura and E. S. Kuh, *Efficient Algorithms for Channel Routing*, IEEE Trans. Computer-Aided Design 1(1):25–35, 1982.
- G.-J. Nam, F. Aloul, K. A. Sakallah, and R. A. Rutenbar, *A Comparative Study of Two Boolean Formulations of FPGA Detailed Routing Constraints*, IEEE Trans. Computers 53(6):688–696, 2004.
