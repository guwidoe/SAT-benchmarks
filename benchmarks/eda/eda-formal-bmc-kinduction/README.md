# EDA Formal Verification: Bounded Model Checking & k-Induction (`eda-formal-bmc-kinduction`)

![EDA formal verification bounded model checking and k-induction unrolling over sequential hardware pipelines, FIFOs, and arbiters](diagram.svg)

*Figure: Sequential hardware formal verification via SAT-based Bounded Model Checking (BMC, $k$-cycle trace unrolling from reset $I(s_0)$ searching for counterexamples) and $k$-Induction (inductive step from arbitrary states $s_0$ proving universal safety UNSAT). Regenerated via [`src/gen_diagram.py`](src/gen_diagram.py).*

## Provenance & Credit

- **Author:** Luke Hutchison ([`lukehutch`](https://github.com/lukehutch))
- **License:** MIT License ([`../../../LICENSE`](../../../LICENSE))

## Problem Description

Sequential hardware **Formal Verification & Model Checking** benchmarks translating Register-Transfer Level (RTL) finite-state machines and safety properties into combinational AIGER 1.9 unrollings for both bug-hunting (**Bounded Model Checking**, Biere et al., TACAS 1999) and unbounded safety proofs (**$k$-Induction**, Sheeran, Singh, & Stålmarck, FMCAD 2000):

- **16-bit Pipelined ALU Forwarding-Hazard BMC (SAT):** `bmc_pipe_alu_bug_k8` and `bmc_pipe_alu_bug_k12` unroll 8 and 12 cycles from reset comparing an architectural ISA reference accumulator against a pipelined implementation carrying a subtle multi-cycle carry-overflow forwarding bypass bug.
- **16-bit Pipelined ALU Carry-Select $k$-Induction Proofs (UNSAT):** `kind_pipe_alu_safe_k6` and `kind_pipe_alu_safe_k10` encode the 6-step and 10-step inductive steps proving equivalence between ripple-carry and split carry-select (including saturating arithmetic) pipelines from unconstrained symbolic initial states.
- **Circular Ring-Buffer FIFO Overflow BMC & Invariant $k$-Induction (SAT / UNSAT):** `bmc_fifo_overflow_k10` and `bmc_fifo_overflow_k14` synthesize minimal 10-cycle and 14-cycle push/pop traces exposing wrap-pointer full-flag bypass bugs; `kind_fifo_inv_k8` proves the pointer-occupancy invariant of the corrected FIFO controller via 8-step $k$-induction.
- **Token-Ring Mutual-Exclusion Arbiter $k$-Induction (UNSAT):** `kind_arbiter_mutex_k8` proves one-hot token preservation and mutual exclusion across an 8-client round-robin hardware bus arbiter.

- **Origin:** **Original** Python generator ([`src/generate.py`](src/generate.py), zero external dependencies, MIT [`../../../LICENSE`](../../../LICENSE)).
- **Why they matter in EDA:** BMC and $k$-induction form the core of industrial hardware model checkers (e.g., Berkeley ABC, JasperGold, VC Formal), coupling arithmetic datapaths, control-state transitions, and multi-cycle temporal dependencies.

## Corpus & Data Sizes

### Directory Layout & Regeneration

- `aig-orig/` — Original native **Binary AIGER 1.9** circuits (`33.3 KB`, generated via `python3 src/generate.py`).
- `cnf-converted/` — Lossless Tseitin **DIMACS `.cnf.xz`** conversions (`304.7 KB`).
- `xcnf-converted/` — Native-XOR **[CryptoMiniSat](https://github.com/msoos/cryptominisat) `.xcnf.xz`** conversions (`286.0 KB`).
- `anf-converted/` — Lossless linear-size **DIMACS-ANF `.anf.xz`** conversions (`112.6 KB`, degree $\le 2$, generated via `sat-bench-tools aig-to-anf --verify`).
- **[`expected.tsv`](expected.tsv)** — Ground-truth verdict manifest for all 8 instances (**4 SAT / 4 UNSAT**).
- `src/` — Standalone generator [`src/generate.py`](src/generate.py) and SVG diagram script [`src/gen_diagram.py`](src/gen_diagram.py).

### Problem Parameters & Data Sizes

| Instance | Verification Task | Unroll $k$ | Verdict | AIG Inputs | AIG ANDs | `.aig.xz` | CNF Vars | CNF Clauses | `.cnf.xz` | `.xcnf.xz` | `.anf.xz` |
|---|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bmc_fifo_overflow_k10` | 8-entry FIFO wrap-around BMC | 10 | SAT | 20 | 880 | 1.0 KB | 900 | 2,641 | 6.6 KB | 5.9 KB | 3.2 KB |
| `bmc_fifo_overflow_k14` | Dual-watermark FIFO wrap BMC | 14 | SAT | 28 | 1,386 | 1.0 KB | 1,414 | 4,159 | 10.3 KB | 9.2 KB | 4.8 KB |
| `bmc_pipe_alu_bug_k8` | 16b ALU bypass-hazard BMC | 8 | SAT | 144 | 6,773 | 6.5 KB | 6,917 | 20,320 | 49.3 KB | 46.5 KB | 17.8 KB |
| `bmc_pipe_alu_bug_k12` | 16b ALU deep bypass-hazard BMC | 12 | SAT | 216 | 10,332 | 9.1 KB | 10,548 | 30,997 | 74.9 KB | 70.8 KB | 26.5 KB |
| `kind_arbiter_mutex_k8` | 8-client token-ring arbiter $k$-ind | 8 | UNSAT | 80 | 3,559 | 3.0 KB | 3,639 | 10,678 | 25.6 KB | 25.6 KB | 11.9 KB |
| `kind_fifo_inv_k8` | Circular FIFO invariant $k$-ind | 8 | UNSAT | 31 | 1,584 | 0.7 KB | 1,615 | 4,753 | 12.0 KB | 9.8 KB | 4.4 KB |
| `kind_pipe_alu_safe_k6` | 16b ALU carry-select $k$-ind | 6 | UNSAT | 140 | 6,315 | 4.2 KB | 6,455 | 18,946 | 45.8 KB | 42.5 KB | 16.3 KB |
| `kind_pipe_alu_safe_k10` | 16b saturating ALU $k$-ind | 10 | UNSAT | 212 | 11,203 | 7.7 KB | 11,415 | 33,610 | 80.3 KB | 75.6 KB | 27.6 KB |

## Benchmark Results

Evaluated on an AMD Ryzen 9 5950X (Linux, 1 dedicated physical core per job, identical uncompressed flat `.cnf` inputs for all CNF solvers and `.xcnf` for CryptoMiniSat 5.18.0 XCNF, $T_{\max} = 60\text{ s}$, PAR-2 penalty $120{,}000\text{ ms}$, 0 verdict disagreements, 100% SAT models raw-CNF verified):

| Instance | Verdict | Frobenius 1C | [CaDiCaL](https://github.com/arminbiere/cadical) 3.1.0 | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (CNF) | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (XCNF) | [dense-solver](https://github.com/libdense/dense-solver) 0.0.4 | [Kissat](https://github.com/arminbiere/kissat) 4.0.4 |
|---|:---:|---:|---:|---:|---:|---:|---:|
| `bmc_fifo_overflow_k10` | SAT | **20.88 ms** | 31.90 ms | 122.49 ms | 71.18 ms | 21.19 ms | 61.25 ms |
| `bmc_fifo_overflow_k14` | SAT | **16.48 ms** | 81.41 ms | 245.09 ms | 182.27 ms | 197.94 ms | 219.51 ms |
| `bmc_pipe_alu_bug_k8` | SAT | 446.15 ms | **10.69 ms** | 718.29 ms | 837.52 ms | 140.18 ms | 262.75 ms |
| `bmc_pipe_alu_bug_k12` | SAT | 1,276.30 ms | **31.13 ms** | 1,068.87 ms | 1,240.60 ms | 738.75 ms | 443.26 ms |
| `kind_arbiter_mutex_k8` | UNSAT | **11.10 ms** | 25.20 ms | 538.96 ms | 575.36 ms | 109.80 ms | 51.44 ms |
| `kind_fifo_inv_k8` | UNSAT | 40.93 ms | 20.88 ms | 182.16 ms | 91.45 ms | **20.86 ms** | 51.04 ms |
| `kind_pipe_alu_safe_k6` | UNSAT | **31.06 ms** | 41.05 ms | 697.97 ms | 857.68 ms | 71.41 ms | 71.28 ms |
| `kind_pipe_alu_safe_k10` | UNSAT | 151.82 ms | 101.41 ms | 1,604.17 ms | 908.14 ms | 101.51 ms | **61.22 ms** |
| **Solved ($T_{\max}=60\text{ s}$)** | — | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* | **8 / 8**<br>*(highest)* |
| **Total PAR-2** | — | 1,994.72 ms<br>*(5.80x slower)* | **343.67 ms**<br>*(fastest)* | 5,177.99 ms<br>*(15.07x slower)* | 4,764.20 ms<br>*(13.86x slower)* | 1,401.64 ms<br>*(4.08x slower)* | 1,221.74 ms<br>*(3.56x slower)* |

*(On native `.aig` and `.xcnf` inputs, Frobenius 1C completes all 8/8 instances in `1,228.86 ms` and `1,154.83 ms`, respectively — including `30.93 ms` on `kind_pipe_alu_safe_k10` `.aig` and `11.69 ms` on `bmc_fifo_overflow_k10` `.aig`.)*

<!-- BEGIN_STRUCTURAL_ANALYSIS -->
## Phase-Transition & Structural Analysis

*Auto-generated by [`../../../src/analyze_benchmarks.py`](../../../src/analyze_benchmarks.py). Position relative to the critical phase transition is measured by $\rho_{\mathrm{crit}} = \frac{1}{n}\sum_k m_k / \alpha_c(k)$ (exact $\alpha/\alpha_c(k)$ for pure $k$-SAT; effective critical threshold $\alpha_c^{\mathrm{eff}} = \alpha/\rho_{\mathrm{crit}}$; `Under` $<0.90\times$, `Near-crit` $0.90\text{--}1.10\times$, `Over` $>1.10\times$), alongside Gent–Walsh annealed constrainedness $\kappa = -\frac{1}{n}\sum_i \log_2(1-2^{-k_i})$ (AAAI 1996), clause-length profile ($\bar{k}$, `%Bin`, `%Horn`), variable-degree CV ($\sigma_d/\bar{d}$, uniformity vs. hub skew), and extracted native XOR parity clauses.*

| Instance | Active $n$ | Clauses $m$ | $\alpha=m/n$ | $\alpha_c^{\mathrm{eff}}$ | $\rho_{\mathrm{crit}}$ (Regime) | $\kappa$ | $\bar{k}$ ($k_{\max}$) | Bin% | Horn% | Pos% | Deg CV | XORs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bmc_fifo_overflow_k10` | 899 | 2,641 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 72% | 43% | 0.81 | 51 |
| `bmc_fifo_overflow_k14` | 1,413 | 4,159 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 72% | 43% | 0.81 | 83 |
| `bmc_pipe_alu_bug_k12` | 10,548 | 30,997 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 1.30 | 244 |
| `bmc_pipe_alu_bug_k8` | 6,917 | 20,320 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 1.30 | 159 |
| `kind_arbiter_mutex_k8` | 3,639 | 10,678 | 2.93 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 80% | 43% | 0.92 | 0 |
| `kind_fifo_inv_k8` | 1,615 | 4,753 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 73% | 43% | 0.64 | 135 |
| `kind_pipe_alu_safe_k10` | 11,415 | 33,610 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 1.34 | 256 |
| `kind_pipe_alu_safe_k6` | 6,455 | 18,946 | 2.94 | 1.34 | **2.19x** (Over) | 1.00 | 2.33 (3) | 67% | 71% | 43% | 1.32 | 190 |

**Collection Phase-Transition Summary (8 instances, 4 formats: 8 CNF / 8 AIG / 8 XCNF / 8 ANF):** median $\rho_{\mathrm{crit}} = 2.19\times$ (range `2.19x–2.19x`), median $\kappa = 1.00$, regime split **0 Under / 0 Near-critical / 8 Over**, total extracted native XOR parity clauses = **1,118**, total ANF equations = **32,466**.
<!-- END_STRUCTURAL_ANALYSIS -->

## References

- A. Biere, A. Cimatti, E. M. Clarke, and Y. Zhu, *Symbolic Model Checking without BDDs*, Tools and Algorithms for the Construction and Analysis of Systems (TACAS 1999), LNCS 1579:193–207, 1999.
- M. Sheeran, S. Singh, and G. Stålmarck, *Checking Safety Properties Using Induction and a SAT-Solver*, Formal Methods in Computer-Aided Design (FMCAD 2000), LNCS 1954:108–125, 2000.
- A. Biere, *The AIGER And-Inverter Graph (AIG) Format Version 20071012 / 1.9*, FMV Reports Series, Johannes Kepler University Linz, 2011.
- K. L. McMillan, *Interpolation and SAT-Based Model Checking*, Computer Aided Verification (CAV 2003), LNCS 2725:1–13, 2003.
