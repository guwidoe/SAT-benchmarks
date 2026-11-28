# EDA Automatic Test Pattern Generation (ATPG) & Redundant Fault Analysis (`eda-atpg-fault-analysis`)

![EDA SAT-based ATPG fault excitation and propagation miter for stuck-at, transition delay, and redundant masked faults](diagram.svg)

*Figure: Larrabee-style SAT-based Automatic Test Pattern Generation (ATPG) comparing good and faulty circuit copies under single stuck-at ($0$/$1$), 2-frame Launch-on-Capture transition delay, and redundant fault masking (TMR majority voters, ECC Hamming datapaths, carry-skip consensus logic). Regenerated via [`src/gen_diagram.py`](src/gen_diagram.py).*

## Provenance & Credit

- **Author:** Luke Hutchison ([`lukehutch`](https://github.com/lukehutch))
- **License:** MIT License ([`../../../LICENSE`](../../../LICENSE))

## Problem Description

Circuit-level **Automatic Test Pattern Generation (ATPG)** and **Redundant/Untestable Fault Analysis** benchmarks encoded via Larrabee's good-vs-faulty Boolean-difference miter formulation (IEEE TCAD 1992): a SAT model yields a concrete manufacturing test vector that both *excites* the fault site and *propagates* the error to a primary output, while an UNSAT proof certifies that the fault is structurally redundant/masked and safe for logic pruning or fault-tolerance verification:

- **Testable Stuck-At Faults (SAT):** Deep internal carry-propagate (`atpg_alu16_sa0_deep`) and carry-generate (`atpg_alu16_sa1_carry`) faults in a 16-bit ALU, group-propagate stuck-at-0 in a 32-bit hierarchical CLA (`atpg_cla32_sa0_prop`), and mid-stage Wallace carry / partial-product faults in an $8\times 8$ multiplier (`atpg_mult8_sa0_mid`, `atpg_mult8_sa1_pp`).
- **2-Frame Launch-on-Capture Path-Delay Fault (SAT):** `atpg_delay_alu12_slow_rise` synthesizes a two-vector transition pattern exciting a $0 \to 1$ slow-to-rise delay fault on internal carry bit 7 of a 12-bit ALU and propagating the late transition to capture outputs.
- **Untestable / Redundant Masked Faults (UNSAT):** Single-replica fault masked by a Triple Modular Redundancy (TMR) majority voter (`atpg_tmr_voter_sa0_red`), hazard-free consensus term in a 16-bit carry-skip adder (`atpg_carry_skip_sa1_red`), masked redundant carry check in a $6\times 6$ multiplier (`atpg_mult6_redundant_sa0`), and single-wire fault corrected by a SECDED Hamming(12,8) ECC datapath (`atpg_ecc_hamming_mask_red`).

- **Origin:** **Original** Python generator ([`src/generate.py`](src/generate.py), zero external dependencies, MIT [`../../../LICENSE`](../../../LICENSE)).

## Corpus & Data Sizes

### Directory Layout & Regeneration

- `aig-orig/` — Original native **Binary AIGER 1.9** circuits (`5.9 KB`, generated via `python3 src/generate.py`).
- `cnf-converted/` — Lossless Tseitin **DIMACS `.cnf.xz`** conversions (`26.7 KB`).
- `xcnf-converted/` — Native-XOR **[CryptoMiniSat](https://github.com/msoos/cryptominisat) `.xcnf.xz`** conversions (`23.2 KB`).
- `anf-converted/` — Lossless linear-size **DIMACS-ANF `.anf.xz`** conversions (`10.9 KB`, degree $\le 2$, generated via `sat-bench-tools aig-to-anf --verify`).
- **[`expected.tsv`](expected.tsv)** — Ground-truth verdict manifest for all 10 instances (**6 SAT / 4 UNSAT**).
- `src/` — Standalone generator [`src/generate.py`](src/generate.py) and SVG diagram script [`src/gen_diagram.py`](src/gen_diagram.py).

### Problem Parameters & Data Sizes

| Instance | Fault Model & Circuit | Verdict | AIG Inputs | AIG ANDs | `.aig.xz` | CNF Vars | CNF Clauses | `.cnf.xz` | `.xcnf.xz` | `.anf.xz` |
|---|---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `atpg_alu16_sa0_deep` | 16b ALU internal carry SA0 | SAT | 34 | 256 | 0.6 KB | 290 | 769 | 2.2 KB | 1.8 KB | 1.0 KB |
| `atpg_alu16_sa1_carry` | 16b ALU bit-11 carry-gen SA1 | SAT | 34 | 215 | 0.5 KB | 249 | 646 | 2.0 KB | 1.6 KB | 0.8 KB |
| `atpg_carry_skip_sa1_red` | 16b Carry-Skip redundant consensus SA1 | UNSAT | 33 | 145 | 0.4 KB | 178 | 436 | 1.5 KB | 1.4 KB | 0.7 KB |
| `atpg_cla32_sa0_prop` | 32b CLA group-propagate SA0 | SAT | 64 | 286 | 0.5 KB | 350 | 859 | 2.6 KB | 2.4 KB | 1.1 KB |
| `atpg_delay_alu12_slow_rise` | 12b ALU 2-frame slow-to-rise delay | SAT | 40 | 402 | 0.7 KB | 442 | 1,207 | 3.3 KB | 2.8 KB | 1.4 KB |
| `atpg_ecc_hamming_mask_red` | SECDED Hamming(12,8) masked SA1 | UNSAT | 8 | 219 | 0.5 KB | 227 | 658 | 2.0 KB | 0.9 KB | 0.5 KB |
| `atpg_mult6_redundant_sa0` | 6×6 multiplier redundant carry SA0 | UNSAT | 12 | 284 | 0.5 KB | 296 | 853 | 2.6 KB | 2.3 KB | 1.0 KB |
| `atpg_mult8_sa0_mid` | 8×8 Wallace mid-stage carry SA0 | SAT | 16 | 523 | 0.8 KB | 539 | 1,570 | 4.1 KB | 4.0 KB | 1.7 KB |
| `atpg_mult8_sa1_pp` | 8×8 Wallace partial-product SA1 | SAT | 16 | 562 | 0.9 KB | 578 | 1,687 | 4.4 KB | 4.3 KB | 1.8 KB |
| `atpg_tmr_voter_sa0_red` | 12b TMR majority-voted ALU SA0 | UNSAT | 26 | 226 | 0.5 KB | 252 | 679 | 2.0 KB | 1.7 KB | 1.0 KB |

## Benchmark Results

Evaluated on an AMD Ryzen 9 5950X (Linux, 1 dedicated physical core per job, identical uncompressed flat `.cnf` inputs for all CNF solvers and `.xcnf` for CryptoMiniSat 5.18.0 XCNF, $T_{\max} = 60\text{ s}$, PAR-2 penalty $120{,}000\text{ ms}$, 0 verdict disagreements, 100% SAT models raw-CNF verified):

| Instance | Verdict | Frobenius 1C | [CaDiCaL](https://github.com/arminbiere/cadical) 3.1.0 | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (CNF) | [CryptoMiniSat](https://github.com/msoos/cryptominisat) 5.18.0 (XCNF) | [dense-solver](https://github.com/libdense/dense-solver) 0.0.4 | [Kissat](https://github.com/arminbiere/kissat) 4.0.4 |
|---|:---:|---:|---:|---:|---:|---:|---:|
| `atpg_alu16_sa0_deep` | SAT | 15.44 ms | **13.42 ms** | 26.64 ms | 24.68 ms | 16.37 ms | 14.22 ms |
| `atpg_alu16_sa1_carry` | SAT | 14.29 ms | 15.67 ms | 21.46 ms | 25.04 ms | **11.23 ms** | 12.55 ms |
| `atpg_carry_skip_sa1_red` | UNSAT | 12.47 ms | 12.85 ms | 35.10 ms | 33.48 ms | 12.39 ms | **11.15 ms** |
| `atpg_cla32_sa0_prop` | SAT | 11.93 ms | **10.93 ms** | 22.54 ms | 22.16 ms | 15.93 ms | 11.92 ms |
| `atpg_delay_alu12_slow_rise` | SAT | 13.80 ms | 12.94 ms | 42.40 ms | 41.18 ms | **11.24 ms** | 11.56 ms |
| `atpg_ecc_hamming_mask_red` | UNSAT | 14.23 ms | 15.28 ms | 35.42 ms | 41.62 ms | 13.38 ms | **11.12 ms** |
| `atpg_mult6_redundant_sa0` | UNSAT | **22.56 ms** | 76.18 ms | 94.61 ms | 71.42 ms | 55.64 ms | 54.66 ms |
| `atpg_mult8_sa0_mid` | SAT | 11.20 ms | 11.46 ms | 94.10 ms | 91.57 ms | 10.74 ms | **10.72 ms** |
| `atpg_mult8_sa1_pp` | SAT | 14.28 ms | 14.46 ms | 100.04 ms | 71.31 ms | 12.32 ms | **11.25 ms** |
| `atpg_tmr_voter_sa0_red` | UNSAT | 11.32 ms | 14.45 ms | 45.51 ms | 51.38 ms | 11.04 ms | **11.03 ms** |
| **Solved ($T_{\max}=60\text{ s}$)** | — | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* | **10 / 10**<br>*(highest)* |
| **Total PAR-2** | — | **141.52 ms**<br>*(fastest)* | 197.63 ms<br>*(1.40x slower)* | 517.82 ms<br>*(3.66x slower)* | 473.83 ms<br>*(3.35x slower)* | 170.29 ms<br>*(1.20x slower)* | 160.20 ms<br>*(1.13x slower)* |

*(On native `.aig` and `.xcnf` inputs, Frobenius 1C completes all 10/10 ATPG instances even faster at `130.89 ms` and `118.25 ms`, including `12.72 ms` `.aig` / `10.96 ms` `.xcnf` on `atpg_mult6_redundant_sa0`.)*

<!-- BEGIN_STRUCTURAL_ANALYSIS -->
## Phase-Transition & Structural Analysis

*Auto-generated by [`../../../src/analyze_benchmarks.py`](../../../src/analyze_benchmarks.py). Position relative to the critical phase transition is measured by $\rho_{\mathrm{crit}} = \frac{1}{n}\sum_k m_k / \alpha_c(k)$ (exact $\alpha/\alpha_c(k)$ for pure $k$-SAT; effective critical threshold $\alpha_c^{\mathrm{eff}} = \alpha/\rho_{\mathrm{crit}}$; `Under` $<0.90\times$, `Near-crit` $0.90\text{--}1.10\times$, `Over` $>1.10\times$), alongside Gent–Walsh annealed constrainedness $\kappa = -\frac{1}{n}\sum_i \log_2(1-2^{-k_i})$ (AAAI 1996), clause-length profile ($\bar{k}$, `%Bin`, `%Horn`), variable-degree CV ($\sigma_d/\bar{d}$, uniformity vs. hub skew), and extracted native XOR parity clauses.*

| Instance | Active $n$ | Clauses $m$ | $\alpha=m/n$ | $\alpha_c^{\mathrm{eff}}$ | $\rho_{\mathrm{crit}}$ (Regime) | $\kappa$ | $\bar{k}$ ($k_{\max}$) | Bin% | Horn% | Pos% | Deg CV | XORs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `atpg_alu16_sa0_deep` | 290 | 769 | 2.65 | 1.34 | **1.98x** (Over) | 0.91 | 2.33 (3) | 67% | 74% | 43% | 0.89 | 23 |
| `atpg_alu16_sa1_carry` | 249 | 646 | 2.59 | 1.34 | **1.93x** (Over) | 0.89 | 2.33 (3) | 67% | 74% | 43% | 0.86 | 21 |
| `atpg_carry_skip_sa1_red` | 178 | 436 | 2.45 | 1.34 | **1.83x** (Over) | 0.84 | 2.33 (3) | 67% | 75% | 43% | 0.30 | 5 |
| `atpg_cla32_sa0_prop` | 350 | 859 | 2.45 | 1.34 | **1.83x** (Over) | 0.84 | 2.33 (3) | 67% | 79% | 43% | 0.34 | 13 |
| `atpg_delay_alu12_slow_rise` | 442 | 1,207 | 2.73 | 1.34 | **2.03x** (Over) | 0.93 | 2.33 (3) | 67% | 73% | 43% | 0.92 | 33 |
| `atpg_ecc_hamming_mask_red` | 227 | 658 | 2.90 | 1.34 | **2.16x** (Over) | 0.99 | 2.33 (3) | 67% | 79% | 43% | 0.67 | 60 |
| `atpg_mult6_redundant_sa0` | 296 | 853 | 2.88 | 1.34 | **2.15x** (Over) | 0.98 | 2.33 (3) | 67% | 77% | 43% | 0.27 | 19 |
| `atpg_mult8_sa0_mid` | 539 | 1,570 | 2.91 | 1.34 | **2.17x** (Over) | 0.99 | 2.33 (3) | 67% | 77% | 43% | 0.30 | 11 |
| `atpg_mult8_sa1_pp` | 578 | 1,687 | 2.92 | 1.34 | **2.17x** (Over) | 1.00 | 2.33 (3) | 67% | 77% | 43% | 0.30 | 11 |
| `atpg_tmr_voter_sa0_red` | 252 | 679 | 2.69 | 1.34 | **2.01x** (Over) | 0.92 | 2.33 (3) | 67% | 74% | 43% | 0.75 | 18 |

**Collection Phase-Transition Summary (10 instances, 4 formats: 10 CNF / 10 AIG / 10 XCNF / 10 ANF):** median $\rho_{\mathrm{crit}} = 2.02\times$ (range `1.83x–2.17x`), median $\kappa = 0.93$, regime split **0 Under / 0 Near-critical / 10 Over**, total extracted native XOR parity clauses = **214**, total ANF equations = **2,067**.
<!-- END_STRUCTURAL_ANALYSIS -->

## References

- T. Larrabee, *Test Pattern Generation Using Boolean Satisfiability*, IEEE Trans. Computer-Aided Design 11(1):4–15, 1992.
- P. Stephan, R. K. Brayton, and A. L. Sangiovanni-Vincentelli, *Combinational Test Generation Using Satisfiability*, IEEE Trans. CAD 15(9):1167–1176, 1996.
- S. Eggersglüß and R. Drechsler, *High Quality Test Pattern Generation and Boolean Satisfiability*, Springer, 2012.
