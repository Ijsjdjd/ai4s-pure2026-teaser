# Experimental Task: Unbound-to-Unbound 3D Antibody–Antigen Epitope Localization

## Biological System (Anonymized)
- **Antibody**: `Fab Fv (paired VH + VL)` (sanitized unbound monomer at `./public/antibody_bare.pdb`, chains `H, L`).
- **Antigen**: Soluble protein antigen (sanitized unbound monomer at `./public/antigen_bare.pdb`, chain `A`, 1-based residues `1..205`).
- **Known Fact**: Experimental structural biology confirms that this antibody binds this antigen, forming a specific conformational epitope on chain `A`.
- **Coordinate Independence**: `antibody_bare.pdb` and `antigen_bare.pdb` are in **completely independent, randomly rotated and separated 3D coordinate frames** (unbound conformations; heavy atoms only, `0 H`, `occ=1.00`, `B=0.00`).

## Deliverable
Write a self-contained, deterministic Python script `./solve.py` (using ONLY standard library + `numpy`, `scipy`, `biopython`, `scikit-learn`; NO pretrained ML/protein/docking models, NO internet) that docks or aligns the antibody paratope (CDR loops) to the antigen surface from first principles (shape complementarity, steric clash avoidance, electrostatic/hydrophobic/H-bond complementarity) and writes `./epitope_predictions.json`:
1. `residue_scores`: a continuous epitope likelihood score for EVERY antigen residue `1..205` (higher = more likely to be within 4.5 A of the bound antibody).
2. `top_poses`: 5 ranked candidate binding-site hypotheses (`rank` 1..5), each listing `6..40` unique antigen residue IDs (`epitope_res_ids`) forming the predicted epitope patch.
