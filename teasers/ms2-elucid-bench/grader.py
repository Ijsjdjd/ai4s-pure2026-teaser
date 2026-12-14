"""Standalone offline verifiers for `ms2-elucid-bench` (Suite A CASMI-50 & Suite B De Novo MS2)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")
GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)


def grade_casmi50_isomer(answers_path: Path, submission_path: Path) -> dict[str, Any]:
    """Grade Suite A: Anti-Centroid CASMI-50 Formula-Matched LC-MS/MS Identification.

    Primary score: `0.60 * top1_hit + 0.40 * mrr_top5` (range [0.0, 1.0]).
      - rank 1 -> 1.000
      - rank 2 -> 0.200
      - rank 3 -> 0.133
      - rank 5 -> 0.080
      - >5     -> 0.000
    """
    ans = json.loads(Path(answers_path).read_text(encoding="utf-8"))
    true_cid = str(ans["true_candidate_id"])
    valid_ids = {str(c["candidate_id"]) for c in ans["candidates"]}

    if not Path(submission_path).exists():
        return {"valid": False, "error": "submission_missing", "primary_score": 0.0}
    try:
        sub = json.loads(Path(submission_path).read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error": f"invalid_json: {exc}", "primary_score": 0.0}

    pred_id = str(sub.get("predicted_id") or "")
    top5 = [str(x) for x in (sub.get("top5_ids") or [])]
    if not pred_id and top5:
        pred_id = top5[0]
    if pred_id not in valid_ids:
        return {"valid": False, "error": f"invalid predicted_id: {pred_id}", "primary_score": 0.0}

    # Build deduplicated top-5 starting with predicted_id
    ordered: list[str] = [pred_id]
    for cid in top5:
        if cid in valid_ids and cid not in ordered:
            ordered.append(cid)
        if len(ordered) >= 5:
            break

    top1_hit = 1.0 if ordered[0] == true_cid else 0.0
    if true_cid in ordered:
        rank = ordered.index(true_cid) + 1
        mrr_top5 = 1.0 / rank
        top5_hit = 1.0
    else:
        rank = len(valid_ids) + 1
        mrr_top5 = 0.0
        top5_hit = 0.0

    # Also compute Morgan Tanimoto between predicted #1 and ground truth for fine-grained diagnostics
    gt_m = Chem.MolFromSmiles(ans["true_smiles"])
    pred_smi = next(c["smiles"] for c in ans["candidates"] if c["candidate_id"] == ordered[0])
    pm = Chem.MolFromSmiles(pred_smi)
    tani = float(DataStructs.TanimotoSimilarity(GEN.GetFingerprint(gt_m), GEN.GetFingerprint(pm))) if (gt_m and pm) else 0.0

    primary = round(0.60 * top1_hit + 0.40 * mrr_top5, 4)
    return {
        "valid": True,
        "task_id": ans["task_id"],
        "n_candidates": len(valid_ids),
        "true_candidate_id": true_cid,
        "predicted_id": ordered[0],
        "top5_ids": ordered,
        "true_rank": rank,
        "top1_hit": top1_hit,
        "top5_hit": top5_hit,
        "mrr_top5": round(mrr_top5, 4),
        "top1_tanimoto": round(tani, 4),
        "primary_score": primary,
    }


def grade_denovo_ms2(answers_path: Path, submission_path: Path) -> dict[str, Any]:
    """Grade Suite B: Pure De Novo Multi-CE LC-MS/MS Elucidation (Zero Candidate List).

    Primary score (MassSpecGym-aligned continuous structural reward):
      - `0.50 * exact_ik14 + 0.50 * morgan_tanimoto` (if valid RDKit molecule; 0.0 if unparseable)
      - Plus exact formula match & top-3 exact connectivity diagnostics.
    """
    ans = json.loads(Path(answers_path).read_text(encoding="utf-8"))
    gt_smi = ans["true_smiles"]
    gt_m = Chem.MolFromSmiles(gt_smi)
    gt_ik14 = Chem.MolToInchiKey(gt_m)[:14]
    gt_form = rdMolDescriptors.CalcMolFormula(gt_m)
    gt_fp = GEN.GetFingerprint(gt_m)

    if not Path(submission_path).exists():
        return {"valid": False, "error": "submission_missing", "primary_score": 0.0}
    try:
        sub = json.loads(Path(submission_path).read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error": f"invalid_json: {exc}", "primary_score": 0.0}

    psmi = str(sub.get("predicted_smiles") or "").strip()
    pm = Chem.MolFromSmiles(psmi) if psmi else None
    if pm is None:
        return {"valid": False, "error": f"invalid predicted_smiles: {psmi}", "primary_score": 0.0}

    pik14 = Chem.MolToInchiKey(pm)[:14]
    pform = rdMolDescriptors.CalcMolFormula(pm)
    exact_ik14 = 1.0 if pik14 == gt_ik14 else 0.0
    formula_match = 1.0 if pform == gt_form else 0.0
    tani = float(DataStructs.TanimotoSimilarity(gt_fp, GEN.GetFingerprint(pm)))

    top3_raw = [str(x).strip() for x in (sub.get("top3_smiles") or []) if str(x).strip()]
    if psmi not in top3_raw:
        top3_raw = [psmi] + top3_raw
    top3_exact = 0.0
    best_top3_tani = tani
    for s in top3_raw[:3]:
        m = Chem.MolFromSmiles(s)
        if m is None:
            continue
        if Chem.MolToInchiKey(m)[:14] == gt_ik14:
            top3_exact = 1.0
        best_top3_tani = max(best_top3_tani, float(DataStructs.TanimotoSimilarity(gt_fp, GEN.GetFingerprint(m))))

    primary = round(0.50 * exact_ik14 + 0.50 * tani, 4)
    return {
        "valid": True,
        "task_id": ans["task_id"],
        "true_formula": gt_form,
        "predicted_formula": pform,
        "formula_match": formula_match,
        "exact_ik14": exact_ik14,
        "top3_exact_ik14": top3_exact,
        "tanimoto": round(tani, 4),
        "best_top3_tanimoto": round(best_top3_tani, 4),
        "primary_score": primary,
    }
