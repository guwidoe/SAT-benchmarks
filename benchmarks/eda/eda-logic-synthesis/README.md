# EDA Exact Logic Synthesis & 4-LUT Technology Mapping (`eda-logic-synthesis`)

![EDA exact minimum-gate Boolean logic synthesis and area-optimal 4-LUT FPGA technology mapping](diagram.svg)

*Figure: SAT-based Exact Logic Synthesis (Single Selection Variable encoding with colexicographic symmetry breaking discovering provably minimum 2-input Boolean networks) and Exact 4-LUT Technology Mapping (area-optimal $K$-feasible cut covering of an 8-bit ALU DAG). Regenerated via [`src/gen_diagram.py`](src/gen_diagram.py).*

## Provenance & Credit

- **Author:** Luke Hutchison ([`lukehutch`](https://github.com/lukehutch))
- **License:** MIT License ([`../../../LICENSE`](../../../LICENSE))

## Problem Description

Tight **SAT/UNSAT optimality boundary** benchmarks from **Logic Synthesis & Optimization**, spanning both exact minimum-size Boolean network synthesis (Knuth TAOCP 4A §7.1.2; Haaswijk et al., DAC 2018) and exact FPGA technology mapping:

- **Exact Minimum-Gate Synthesis (SSV Encoding with Sound Symmetry Breaking):** Searches over all 10 normal 2-input Boolean operators ($f(0,0) = 0$) with colexicographic step ordering, non-triviality, and no-duplicate-step symmetry breaking:
  - **1-bit Full Adder** (3 inputs, 2 outputs: `sum`, `cout`) — provably optimal at **5 gates** (`synth_exact_fa_5gates_sat` SAT vs. `synth_exact_fa_4gates_unsat` UNSAT).
  - **3-bit Bijective Nonlinear S-box (Keccak $\chi_3$)** (3 inputs, 3 outputs) — provably optimal at **6 gates** (`synth_exact_sbox3_6gates_sat` SAT vs. `synth_exact_sbox3_5gates_unsat` UNSAT).
  - **2-bit Unsigned Magnitude Comparator** (4 inputs, 2 outputs: $A > B$, $A = B$) — provably optimal at **7 gates** (`synth_exact_comp2b_7gates_sat` SAT vs. `synth_exact_comp2b_6gates_unsat` UNSAT).
- **Exact 4-LUT FPGA Technology Mapping (`synth_lut4_map_alu_sat` / `synth_lut4_map_alu_unsat`):** Enumerates all irredundant $K$-feasible cuts ($K \le 4$) of an 8-bit Carry-Lookahead ALU DAG and encodes exact structural covering with a Sinz sequential cardinality bound — provably tight at **$M^{\ast} = 16$ 4-LUTs** (`16` SAT vs. `15` UNSAT).

- **Origin:** **Original** Python generator ([`src/generate.py`](src/generate.py), zero external dependencies, MIT [`../../../LICENSE`](../../../LICENSE)).

## Corpus & Data Sizes

### Directory Layout & Regeneration

- `cnf-orig/` — Original native **DIMACS `.cnf.xz`** formulas (`77.5 KB`, generated via `python3 src/generate.py`).
- `xcnf-converted/` — Native-XOR **[CryptoMiniSat](https://github.com/msoos/cryptominisat) `.xcnf.xz`** conversions (`77.7 KB`).
- `aig-converted/` — Exact combinational **Binary AIGER 1.9 `.aig.xz`** conversions (`139.3 KB`).
- `anf-converted/` — Lossless linear-size **DIMACS-ANF `.anf.xz`** conversions (`230.2 KB`, degree $\le 3$, generated via [`../../../src/to_anf.py`](../../../src/to_anf.py)).
- **[`expected.tsv`](expected.tsv)** — Ground-truth verdict manifest for all 8 instances (**4 SAT / 4 UNSAT**).
- `src/` — Standalone generator [`src/generate.py`](src/generate.py) and SVG diagram script [`src/gen_diagram.py`](src/gen_diagram.py).

### Problem Parameters & Data Sizes

| Instance | Synthesis Target | Bound | Verdict | CNF Vars | CNF Clauses | `.cnf.xz` | `.xcnf.xz` | AIG ANDs | `.aig.xz` | `.anf.xz` |
|---|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|
| `synth_exact_comp2b_6gates_unsat` | 2-bit Comparator ($A > B, A = B$) | 6 gates | UNSAT | 236 | 8,815 | 13.6 KB | 13.4 KB | 23,744 | 27.2 KB | 51.3 KB |
| `synth_exact_comp2b_7gates_sat` | 2-bit Comparator ($A > B, A = B$) | 7 gates | SAT | 301 | 13,607 | 19.8 KB | 19.8 KB | 36,580 | 38.6 KB | 80.7 KB |
| `synth_exact_fa_4gates_unsat` | 1-bit Full Adder (`sum`, `cout`) | 4 gates | UNSAT | 82 | 1,154 | 2.5 KB | 2.5 KB | 3,181 | 4.9 KB | 7.3 KB |
| `synth_exact_fa_5gates_sat` | 1-bit Full Adder (`sum`, `cout`) | 5 gates | SAT | 115 | 2,163 | 4.3 KB | 4.3 KB | 5,957 | 8.0 KB | 13.8 KB |
| `synth_exact_sbox3_5gates_unsat` | 3-bit Keccak $\chi_3$ S-box | 5 gates | UNSAT | 120 | 2,209 | 4.4 KB | 4.4 KB | 6,056 | 8.0 KB | 14.0 KB |
| `synth_exact_sbox3_6gates_sat` | 3-bit Keccak $\chi_3$ S-box | 6 gates | SAT | 161 | 3,797 | 6.9 KB | 7.0 KB | 10,314 | 12.3 KB | 23.1 KB |
| `synth_lut4_map_alu_sat` | 8-bit CLA ALU 4-LUT covering | 16 LUTs | SAT | 2,722 | 10,897 | 13.2 KB | 13.2 KB | 24,141 | 20.3 KB | 20.2 KB |
| `synth_lut4_map_alu_unsat` | 8-bit CLA ALU 4-LUT covering | 15 LUTs | UNSAT | 2,611 | 10,676 | 12.9 KB | 13.0 KB | 23,590 | 20.1 KB | 19.9 KB |

## Benchmark Results

Evaluated on an AMD Ryzen 9 5950X (Linux, 1 dedicated physical core per job, identical uncompressed flat `.cnf` inputs for all CNF solvers and `.xcnf` for CryptoMiniSat 5.18.0 XCNF, $T_{\max} = 60\text{ s}$, PAR-2 penalty $120{,}000\text{ ms}$, 0 verdict disagreements, 100% SAT models raw-CNF verified):

| Instance | Verdict | Frobenius 1C | [CaDiCaL](https://github.com/arminbiere/cadical) 3.1.0 | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (CNF) | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (XCNF) | [dense-solver](https://github.com/libdense/dense-solver) 0.0.4 | [Kissat](https://github.com/arminbiere/kissat) 4.0.4 |
|---|:---:|---:|---:|---:|---:|---:|---:|
| `synth_exact_comp2b_6gates_unsat` | UNSAT | 419.74 ms | **344.42 ms** | 816.64 ms | 545.53 ms | 484.38 ms | 597.70 ms |
| `synth_exact_comp2b_7gates_sat` | SAT | 199.49 ms | 151.89 ms | 1,010.08 ms | 595.55 ms | **131.75 ms** | 462.84 ms |
| `synth_exact_fa_4gates_unsat` | UNSAT | 10.75 ms | 10.70 ms | 40.83 ms | 61.40 ms | **10.69 ms** | 20.83 ms |
| `synth_exact_fa_5gates_sat` | SAT | **10.76 ms** | 10.78 ms | 142.05 ms | 111.81 ms | 10.78 ms | 40.82 ms |
| `synth_exact_sbox3_5gates_unsat` | UNSAT | **10.65 ms** | 10.83 ms | 111.31 ms | 182.03 ms | 10.66 ms | 50.92 ms |
| `synth_exact_sbox3_6gates_sat` | SAT | 30.76 ms | 20.78 ms | 241.38 ms | 232.54 ms | **10.69 ms** | 208.19 ms |
| `synth_lut4_map_alu_sat` | SAT | 20.75 ms | **10.64 ms** | 193.87 ms | 202.56 ms | 71.48 ms | 19.04 ms |
| `synth_lut4_map_alu_unsat` | UNSAT | 21.11 ms | **18.32 ms** | 218.59 ms | 357.56 ms | 92.99 ms | 41.04 ms |
| **Solved ($T_{\max}=60\text{ s}$)** | — | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* |
| **Total PAR-2** | — | 724.01 ms<br>*(1.25x slower)* | **578.36 ms**<br>*(fastest)* | 2,774.75 ms<br>*(4.80x slower)* | 2,288.98 ms<br>*(3.96x slower)* | 823.42 ms<br>*(1.42x slower)* | 1,441.39 ms<br>*(2.49x slower)* |

*(Frobenius 1C places #2 overall at `724.01 ms`, ahead of dense-solver 0.0.4, Kissat 4.0.4, and CryptoMiniSat 5.18.0; on `.aig` and `.xcnf`, Frobenius 1C completes 8/8 in `851.79 ms` and `852.89 ms`.)*

<!-- BEGIN_STRUCTURAL_ANALYSIS -->
## Phase-Transition & Structural Analysis

*Auto-generated by [`../../../src/analyze_benchmarks.py`](../../../src/analyze_benchmarks.py). Position relative to the critical phase transition is measured by $\rho_{\mathrm{crit}} = \frac{1}{n}\sum_k m_k / \alpha_c(k)$ (exact $\alpha/\alpha_c(k)$ for pure $k$-SAT; effective critical threshold $\alpha_c^{\mathrm{eff}} = \alpha/\rho_{\mathrm{crit}}$; `Under` $<0.90\times$, `Near-crit` $0.90\text{--}1.10\times$, `Over` $>1.10\times$), alongside Gent–Walsh annealed constrainedness $\kappa = -\frac{1}{n}\sum_i \log_2(1-2^{-k_i})$ (AAAI 1996), clause-length profile ($\bar{k}$, `%Bin`, `%Horn`), variable-degree CV ($\sigma_d/\bar{d}$, uniformity vs. hub skew), and extracted native XOR parity clauses.*

| Instance | Active $n$ | Clauses $m$ | $\alpha=m/n$ | $\alpha_c^{\mathrm{eff}}$ | $\rho_{\mathrm{crit}}$ (Regime) | $\kappa$ | $\bar{k}$ ($k_{\max}$) | Bin% | Horn% | Pos% | Deg CV | XORs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `synth_exact_comp2b_6gates_unsat` | 236 | 8,815 | 37.35 | 2.64 | **14.1x** (Over) | 7.26 | 3.48 (36) | 30% | 72% | 29% | 0.67 | 0 |
| `synth_exact_comp2b_7gates_sat` | 301 | 13,607 | 45.21 | 2.52 | **18.0x** (Over) | 8.99 | 3.48 (45) | 33% | 71% | 29% | 0.71 | 0 |
| `synth_exact_fa_4gates_unsat` | 82 | 1,154 | 14.07 | 2.60 | **5.41x** (Over) | 2.81 | 3.40 (15) | 30% | 74% | 31% | 0.49 | 0 |
| `synth_exact_fa_5gates_sat` | 115 | 2,163 | 18.81 | 2.46 | **7.63x** (Over) | 3.83 | 3.44 (21) | 33% | 72% | 30% | 0.55 | 0 |
| `synth_exact_sbox3_5gates_unsat` | 120 | 2,209 | 18.41 | 2.40 | **7.68x** (Over) | 3.82 | 3.41 (21) | 34% | 72% | 30% | 0.58 | 0 |
| `synth_exact_sbox3_6gates_sat` | 161 | 3,797 | 23.58 | 2.26 | **10.5x** (Over) | 5.06 | 3.40 (28) | 38% | 72% | 29% | 0.63 | 0 |
| `synth_lut4_map_alu_sat` | 2,722 | 10,897 | 4.00 | 1.14 | **3.51x** (Over) | 1.52 | 2.22 (18) | 84% | 99% | 29% | 1.06 | 0 |
| `synth_lut4_map_alu_unsat` | 2,611 | 10,676 | 4.09 | 1.13 | **3.60x** (Over) | 1.56 | 2.21 (18) | 84% | 99% | 29% | 1.04 | 0 |

**Collection Phase-Transition Summary (8 instances, 4 formats: 8 CNF / 8 AIG / 8 XCNF / 8 ANF):** median $\rho_{\mathrm{crit}} = 7.66\times$ (range `3.51x–18.0x`), median $\kappa = 3.82$, regime split **0 Under / 0 Near-critical / 8 Over**, total extracted native XOR parity clauses = **0**, total ANF equations = **79,516**.
<!-- END_STRUCTURAL_ANALYSIS -->

## References

- W. Haaswijk, M. Soeken, A. Mishchenko, and G. De Micheli, *SAT-Based Exact Synthesis: Encodings, Topology Families, and Parallelism*, IEEE Trans. CAD 39(4):871–884, 2020 (DAC 2018).
- D. E. Knuth, *The Art of Computer Programming, Volume 4, Fascicle 6: Satisfiability* (§7.1.2 & §7.2.2.2), Addison–Wesley, 2015.
- A. Mishchenko, S. Chatterjee, and R. Brayton, *Improvements to Technology Mapping for LUT-Based FPGAs*, IEEE Trans. CAD 26(2):240–253, 2007.
- C. Sinz, *Towards an Optimal CNF Encoding of Boolean Cardinality Constraints*, CP 2005, LNCS 3709:827–831, 2005.
