# Experimental Definition: Co-Crystal Single-Point (k=1) CDR Deep Mutational Scan — Binding KD (Human PD-L1, Panel AB02)

## Target Antigen(s)
- **Name**: `Human PD-L1` (Bound antigen chain matching chain A in wt_complex_bare.pdb)
- **Source**: `wt_complex_bare.pdb chain A`
```text
AFTVTVPKDLYVVEYGSNMTIECKFPVEKELDLAALIVYWEMEDKNIIQFVHGEEVQHSSYRQRARLLKDQLSLGNAALQITDVKLQDAGVYRCMISYGGADYKRITVKVNAP
```

## Reference Wild-Type Antibody Anchor (Excluded from `targets.csv`)
- **Name**: `WT_AB02` — measured relative_reference: `WT baseline (excluded from targets.csv)`
- **WT VH** (118 aa):
```text
EVQLVESGGGLVQPGGSLRLSCAASGFTFSDSWIHWVRQAPGKGLEWVAWISPYGGSTYYADSVKGRFTISADTSKNTAYLQMNSLRAEDTAVYYCARRHWPGGFDYWGQGTLVTVSS
```
- **WT VL** (107 aa):
```text
DIQMTQSPSSLSASVGDRVTITCRASQDVSTAVAWYQQKPGKAPKLLIYSASFLYSGVPSRFSGSGSGTDFTLTISSLQPEDFATYYCQQYLYHPATFGQGTKVEIK
```

## Antibody Candidates & Format
- Modality: IgG (paired VH + VL, strict k=1 DMS)
- Group `g1` (**492** candidates): endpoint `single_molecule_kd_nm` (`nM`), direction `lower_first` — Rank 1 = LOWEST value first (best -> worst), weight `1.0`.
- Candidate IDs (`exp_...`) are anonymized random hashes and rows are shuffled once with a fixed seed; IDs and row order carry zero information.

## Assay Protocol & Notes
Strict single-point (k=1) CDR mutational scan (492 variants; zero mutation-count shortcut) measured by quantitative single-molecule binding assay against Human PD-L1. Lower KD_nM = tighter binding. Loss-of-function non-binders are tied at the censored detection ceiling 100,000 nM.

## Reference 3D Complex Structure
- Sanitized experimental wild-type antibody–antigen complex coordinates are provided at `/workspace/public/structures/wt_complex_bare.pdb` (chains `H` = VH Fv, `L` = VL Fv, `A` = bound antigen; 1-based numbering matches `targets.csv` and `substitutions_in_reference`; heavy atoms only, `occ=1.00`, `B=0.00`).
