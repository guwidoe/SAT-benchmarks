# EDA Combinational & Sequential Equivalence Checking Miters (`eda-equivalence-checking`)

![EDA combinational and sequential equivalence checking miters comparing adders, Booth vs Dadda multipliers, ALUs, and retimed MAC pipelines](diagram.svg)

*Figure: Combinational Equivalence Checking (CEC) and Sequential Equivalence Checking (SEC) miter verification comparing golden RTL circuits against optimized or retimed netlists (Brent–Kung vs. Sklansky adders, Carry-Select vs. CLA, Radix-4 Booth vs. Dadda multipliers, optimized 16-bit ALUs, and retimed 8-bit MAC pipelines). Regenerated via [`src/gen_diagram.py`](src/gen_diagram.py).*

## Provenance & Credit

- **Author:** Luke Hutchison ([`lukehutch`](https://github.com/lukehutch))
- **License:** MIT License ([`../../../LICENSE`](../../../LICENSE))

## Problem Description

Hardware **Combinational Equivalence Checking (CEC)** and **Sequential Equivalence Checking (SEC)** miter benchmarks testing $\bigvee_i (A_i(x) \oplus B_i(x)) = 1$ across both equivalent designs (UNSAT proof of functional equivalence) and subtly buggy synthesis transforms (SAT counterexample input vector):

- **Parallel-Prefix & Carry-Select Adders:** 32-bit Brent–Kung vs. Sklansky (`cec_adder_32b_bk_vs_sklansky`, UNSAT), 24-bit Carry-Select vs. hierarchical Carry-Lookahead (`cec_adder_24b_csel_vs_cla`, UNSAT), and a single-group carry-generate bug (`cec_adder_24b_buggy_carry`, SAT).
- **Radix-4 Booth vs. Dadda Tree Multipliers:** $8\times 8$ (`cec_mult_8x8_booth_vs_dadda`, UNSAT), $10\times 10$ (`cec_mult_10x10_booth_vs_dadda`, UNSAT), and a Booth partial-product sign-extension bug (`cec_mult_8x8_booth_bug`, SAT). Structurally divergent Booth recoding vs. Dadda Wallace-tree reduction shares almost no internal equivalent cut-points, challenging pure CDCL solvers exponentially.
- **16-bit Multi-Operation ALU Synthesis Optimization:** Golden separate-datalink ALU vs. resource-shared unified adder/bit-reversal barrel-shifter netlist (`cec_alu_16b_opt_eq` UNSAT, `cec_alu_16b_opt_bug` SAT).
- **Retimed Multiply-Accumulate (MAC) Pipeline SEC:** Unrolled 4-cycle and 6-cycle sequential equivalence miters comparing an unretimed Dadda-MAC with output register against a pipelined Radix-4 Booth + Brent–Kung MAC with partial-product register (`sec_retimed_mac_k4_eq` UNSAT frontier challenge, `sec_retimed_mac_k6_bug` SAT subtle cycle-4 flush bug).

- **Origin:** **Original** Python generator ([`src/generate.py`](src/generate.py), zero external dependencies, MIT [`../../../LICENSE`](../../../LICENSE)).

## Corpus & Data Sizes

### Directory Layout & Regeneration

- `aig-orig/` — Original native **Binary AIGER 1.9** circuits (`18.2 KB`, generated via `python3 src/generate.py`).
- `cnf-converted/` — Lossless Tseitin **DIMACS `.cnf.xz`** conversions (`136.9 KB`).
- `xcnf-converted/` — Native-XOR **[CryptoMiniSat](https://github.com/msoos/cryptominisat) `.xcnf.xz`** conversions (`120.6 KB`).
- `anf-converted/` — Lossless linear-size **DIMACS-ANF `.anf.xz`** conversions (`49.7 KB`, degree $\le 2$, generated via `sat-bench-tools aig-to-anf --verify`).
- **[`expected.tsv`](expected.tsv)** — Ground-truth verdict manifest for all 10 instances (**4 SAT / 6 UNSAT**).
- `src/` — Standalone generator [`src/generate.py`](src/generate.py) and SVG diagram script [`src/gen_diagram.py`](src/gen_diagram.py).

### Problem Parameters & Data Sizes

| Instance | Miter Architecture | Width / Cycles | Verdict | AIG Inputs | AIG ANDs | `.aig.xz` | CNF Vars | CNF Clauses | `.cnf.xz` | `.xcnf.xz` | `.anf.xz` |
|---|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cec_adder_24b_buggy_carry` | Carry-Select vs. buggy CLA | 24b | SAT | 48 | 551 | 0.8 KB | 599 | 1,654 | 4.6 KB | 4.0 KB | 2.0 KB |
| `cec_adder_24b_csel_vs_cla` | Carry-Select vs. hierarchical CLA | 24b | UNSAT | 48 | 550 | 0.8 KB | 598 | 1,651 | 4.5 KB | 4.0 KB | 2.0 KB |
| `cec_adder_32b_bk_vs_sklansky` | Brent–Kung vs. Sklansky prefix adder | 32b | UNSAT | 64 | 467 | 0.9 KB | 531 | 1,402 | 4.1 KB | 3.3 KB | 1.5 KB |
| `cec_alu_16b_opt_bug` | 16b ALU vs. buggy shared-shifter | 16b | SAT | 39 | 1,559 | 2.1 KB | 1,598 | 4,678 | 10.7 KB | 10.0 KB | 5.3 KB |
| `cec_alu_16b_opt_eq` | 16b ALU vs. optimized shared-shifter | 16b | UNSAT | 39 | 1,552 | 2.1 KB | 1,591 | 4,657 | 10.7 KB | 9.9 KB | 5.2 KB |
| `cec_mult_8x8_booth_bug` | $8\times 8$ buggy Booth vs. Dadda | 8×8 | SAT | 16 | 1,041 | 1.4 KB | 1,057 | 3,124 | 7.8 KB | 6.7 KB | 2.8 KB |
| `cec_mult_8x8_booth_vs_dadda` | $8\times 8$ Radix-4 Booth vs. Dadda | 8×8 | UNSAT | 16 | 1,036 | 1.3 KB | 1,052 | 3,109 | 7.7 KB | 6.7 KB | 2.9 KB |
| `cec_mult_10x10_booth_vs_dadda` | $10\times 10$ Radix-4 Booth vs. Dadda | 10×10 | UNSAT | 20 | 1,623 | 1.9 KB | 1,643 | 4,870 | 12.2 KB | 10.8 KB | 4.1 KB |
| `sec_retimed_mac_k4_eq` | Retimed 8b Booth/BK vs. Dadda MAC | 4 cyc | UNSAT | 68 | 3,758 | 3.0 KB | 3,826 | 11,275 | 27.7 KB | 24.3 KB | 9.0 KB |
| `sec_retimed_mac_k6_bug` | Retimed 8b MAC flush bug SEC | 6 cyc | SAT | 102 | 6,454 | 4.1 KB | 6,556 | 19,363 | 47.0 KB | 41.0 KB | 14.9 KB |

## Benchmark Results

Evaluated on an AMD Ryzen 9 5950X (Linux, 1 dedicated physical core per job, identical uncompressed flat `.cnf` inputs for all CNF solvers and `.xcnf` for CryptoMiniSat 5.18.0 XCNF, $T_{\max} = 60\text{ s}$, PAR-2 penalty $120{,}000\text{ ms}$, 0 verdict disagreements, 100% SAT models raw-CNF verified):

| Instance | Verdict | Frobenius 1C | [CaDiCaL](https://github.com/arminbiere/cadical) 3.1.0 | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (CNF) | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (XCNF) | [dense-solver](https://github.com/libdense/dense-solver) 0.0.4 | [Kissat](https://github.com/arminbiere/kissat) 4.0.4 |
|---|:---:|---:|---:|---:|---:|---:|---:|
| `cec_adder_24b_buggy_carry` | SAT | 12.84 ms | 11.69 ms | 74.33 ms | 41.12 ms | **11.34 ms** | 21.62 ms |
| `cec_adder_24b_csel_vs_cla` | UNSAT | 21.26 ms | 12.22 ms | 77.95 ms | 61.11 ms | **11.04 ms** | 20.86 ms |
| `cec_adder_32b_bk_vs_sklansky` | UNSAT | 10.87 ms | **10.66 ms** | 45.09 ms | 40.95 ms | **10.66 ms** | 11.26 ms |
| `cec_alu_16b_opt_bug` | SAT | **10.95 ms** | 21.02 ms | 427.62 ms | 323.64 ms | 31.59 ms | 26.96 ms |
| `cec_alu_16b_opt_eq` | UNSAT | **32.61 ms** | 45.15 ms | 281.87 ms | 363.89 ms | 55.20 ms | 61.41 ms |
| `cec_mult_8x8_booth_bug` | SAT | 10.92 ms | 20.94 ms | 208.27 ms | 81.13 ms | **10.81 ms** | 30.96 ms |
| `cec_mult_8x8_booth_vs_dadda` | UNSAT | **31.36 ms** | 6,187.37 ms | 6,244.26 ms | 6,334.41 ms | 19.76 s | 4,311.88 ms |
| `cec_mult_10x10_booth_vs_dadda` | UNSAT | **31.10 ms** | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) |
| `sec_retimed_mac_k4_eq` | UNSAT | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) | >60 s (T/O) |
| `sec_retimed_mac_k6_bug` | SAT | **11.16 ms** | 20.97 ms | 505.69 ms | 333.24 ms | 48.12 ms | 18.45 ms |
| **Solved ($T_{\max}=60\text{ s}$)** | — | **9 / 10**<br>*(highest)* | 8 / 10<br>*(-1 worse)* | 8 / 10<br>*(-1 worse)* | 8 / 10<br>*(-1 worse)* | 8 / 10<br>*(-1 worse)* | 8 / 10<br>*(-1 worse)* |
| **Total PAR-2** | — | **120,173.08 ms**<br>*(fastest)* | 246,330.02 ms<br>*(2.05x slower)* | 247,865.08 ms<br>*(2.06x slower)* | 247,579.49 ms<br>*(2.06x slower)* | 259,936.55 ms<br>*(2.16x slower)* | 244,503.40 ms<br>*(2.03x slower)* |

*(Frobenius 1C is the sole solver closing `cec_mult_10x10_booth_vs_dadda` UNSAT — in `31.10 ms` flat `.cnf`, `11.48 ms` `.aig`, and `10.73 ms` `.xcnf` — and beats all five competitors by `137x–630x` on `cec_mult_8x8_booth_vs_dadda`, while `sec_retimed_mac_k4_eq` remains an open 60 s SEC frontier challenge for every solver. On native `.aig` and `.xcnf`, Frobenius 1C totals `120,149.67 ms` and `120,166.97 ms` PAR-2.)*

<!-- BEGIN_STRUCTURAL_ANALYSIS -->
## Phase-Transition & Structural Analysis

*Auto-generated by [`../../../src/analyze_benchmarks.py`](../../../src/analyze_benchmarks.py). Position relative to the critical phase transition is measured by $\rho_{\mathrm{crit}} = \frac{1}{n}\sum_k m_k / \alpha_c(k)$ (exact $\alpha/\alpha_c(k)$ for pure $k$-SAT; effective critical threshold $\alpha_c^{\mathrm{eff}} = \alpha/\rho_{\mathrm{crit}}$; `Under` $<0.90\times$, `Near-crit` $0.90\text{--}1.10\times$, `Over` $>1.10\times$), alongside Gent–Walsh annealed constrainedness $\kappa = -\frac{1}{n}\sum_i \log_2(1-2^{-k_i})$ (AAAI 1996), clause-length profile ($\bar{k}$, `%Bin`, `%Horn`), variable-degree CV ($\sigma_d/\bar{d}$, uniformity vs. hub skew), and extracted native XOR parity clauses.*

| Instance | Active $n$ | Clauses $m$ | $\alpha=m/n$ | $\alpha_c^{\mathrm{eff}}$ | $\rho_{\mathrm{crit}}$ (Regime) | $\kappa$ | $\bar{k}$ ($k_{\max}$) | Bin% | Horn% | Pos% | Deg CV | XORs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cec_adder_24b_buggy_carry` | 599 | 1,654 | 2.76 | 1.34 | **2.06x** (Over) | 0.94 | 2.33 (3) | 67% | 74% | 43% | 0.53 | 38 |
| `cec_adder_24b_csel_vs_cla` | 598 | 1,651 | 2.76 | 1.34 | **2.06x** (Over) | 0.94 | 2.33 (3) | 67% | 74% | 43% | 0.53 | 38 |
| `cec_adder_32b_bk_vs_sklansky` | 531 | 1,402 | 2.64 | 1.34 | **1.97x** (Over) | 0.90 | 2.33 (3) | 67% | 75% | 43% | 0.46 | 44 |
| `cec_alu_16b_opt_bug` | 1,598 | 4,678 | 2.93 | 1.34 | **2.18x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 2.07 | 44 |
| `cec_alu_16b_opt_eq` | 1,591 | 4,657 | 2.93 | 1.34 | **2.18x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 2.07 | 44 |
| `cec_mult_10x10_booth_vs_dadda` | 1,643 | 4,870 | 2.96 | 1.34 | **2.21x** (Over) | 1.01 | 2.33 (3) | 67% | 75% | 43% | 0.69 | 84 |
| `cec_mult_8x8_booth_bug` | 1,057 | 3,124 | 2.96 | 1.34 | **2.20x** (Over) | 1.01 | 2.33 (3) | 67% | 75% | 43% | 0.63 | 60 |
| `cec_mult_8x8_booth_vs_dadda` | 1,052 | 3,109 | 2.96 | 1.34 | **2.20x** (Over) | 1.01 | 2.33 (3) | 67% | 75% | 43% | 0.62 | 59 |
| `sec_retimed_mac_k4_eq` | 3,809 | 11,275 | 2.96 | 1.34 | **2.20x** (Over) | 1.01 | 2.33 (3) | 67% | 75% | 43% | 0.67 | 197 |
| `sec_retimed_mac_k6_bug` | 6,539 | 19,363 | 2.96 | 1.34 | **2.21x** (Over) | 1.01 | 2.33 (3) | 67% | 75% | 43% | 0.67 | 336 |

**Collection Phase-Transition Summary (10 instances, 4 formats: 10 CNF / 10 AIG / 10 XCNF / 10 ANF):** median $\rho_{\mathrm{crit}} = 2.19\times$ (range `1.97x–2.21x`), median $\kappa = 1.00$, regime split **0 Under / 0 Near-critical / 10 Over**, total extracted native XOR parity clauses = **944**, total ANF equations = **13,471**.
<!-- END_STRUCTURAL_ANALYSIS -->

## References

- A. Kuehlmann, V. Paruthi, F. Krohm, and M. K. Ganai, *Robust Boolean Reasoning for Equivalence Checking and Functional Property Verification*, IEEE Trans. CAD 21(12):1377–1394, 2002.
- A. Mishchenko, S. Chatterjee, R. Jiang, and R. K. Brayton, *FRAIGs: A Unifying Representation for Logic Synthesis and Verification*, ERL Technical Report, UC Berkeley, 2005.
- D. Kaufmann, A. Biere, and M. Kauers, *Verifying Large Multipliers by Combining SAT and Computer Algebra*, FMCAD 2019.
- R. P. Brent and H. T. Kung, *A Regular Layout for Parallel Adders*, IEEE Trans. Computers C-31(3):260–264, 1982.
