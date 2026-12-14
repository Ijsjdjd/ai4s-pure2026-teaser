# AI4S Pure-2026 Verifiable Benchmarks (Public Teaser Pack)

Public sample tasks, standalone deterministic CPU verifiers, and SHA-256 commitments for our **5 Pure-2026 Bio & Chemistry Agent Benchmarks** (`383` Pure-2026 tasks total, 0% tabular ML tuning, all holding `GPT-6.2 Astra` to `0.32–0.55`).

> **Why a teaser pack instead of full release?**  
> To prevent test-set contamination into frontier pre-training corpora, the full `383` Pure-2026 test sets, data-construction pipelines, and `10,000+` zero-leakage Pre-2026 RLVR training pools remain **private** (SHA-256 manifest commitments in `PRIVATE_MANIFEST_SHA256.json`). Reach out on X / GitHub (`@Ijsjdjd`) for benchmark evaluations or collaboration.

## 5 Frontier Non-Saturated Benchmarks (`effort=high`, Zero Internet)

| Benchmark | Domain | Pure-2026 Size | DeepSeek V4.1F | Claude Sonnet 5.5 | GPT-6.2 Astra | Public Samples |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **1. `ms2-elucid-bench`** | Zero-Candidate Multi-CE LC-MS/MS De Novo | `133` (`78.2%` 0-PubMed) | `0.303` | `0.324` | **`0.549`** | `teasers/ms2-elucid-bench/` |
| **2. `biolab-funnel`** | Multi-Round Wet-Lab + 42 Stealth 96-Well QC Traps | `68` (`26` + `42` QC) | `+0.147` (QC) | `+0.196` (QC) | **`+0.509`** (QC) | `teasers/biolab-funnel/` |
| **3. `antibody-3d-epitope-bench`** | Real Unbound Apo 3D Epitope Blind Docking | `27` (`20` Fab + `7` VHH) | `0.168` | `0.288` | **`0.319`** | `teasers/antibody-3d-epitope-bench/` |
| **4. `openadmet-bench`** | 1.1% ADMET Needle Funnels + 74 Non-COOH SAR Cliffs | `90` (`16` B + `74` C) | `0.362` (C) | `0.461` (C) | **`0.538`** (C) | `teasers/openadmet-bench/` |
| **5. `antibody-rank-bench`** | Zero-Shot 3D DMS / Fixed-k Epistasis / De Novo | `65` (`26` 3D PDBs) | `+0.240` | `+0.305` | **`+0.377`** | `teasers/antibody-rank-bench/` |

*(Note: `chemlab-funnel` and `rxn-nmr-bench` are retained privately as Tier-2 / RLVR training assets because frontier coding agents saturate binary pass rates / 1D+2D NMR.)*

## Quick Local Verifier Check (Zero GPU, Zero Dependencies Beyond RDKit/NumPy)

```bash
# Example: grade a prediction on ms2-elucid-bench teaser task p26ms_b30_e1a013bb
python3 teasers/ms2-elucid-bench/p26ms_b30_e1a013bb/tests/grade.py --help
```
