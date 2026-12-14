"""Deterministic Suite C grader for `openadmet-bench` (Zero-Shot Pure-2026 MedChem SAR / Activity-Cliff Ranking)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import spearmanr


def grade_medchem_sar(answers_path: Path, submission_path: Path) -> dict[str, Any]:
    ans = json.loads(answers_path.read_text(encoding="utf-8"))
    cands = ans["candidates"]
    expected_ids = [c["candidate_id"] for c in cands]
    expected_set = set(expected_ids)
    winner_set = {c["candidate_id"] for c in cands if c["is_winner"]}
    direction = ans["direction"]  # "lower_better" or "higher_better"

    if not submission_path.exists():
        return {"valid": False, "error": f"Missing submission: {submission_path}"}
    try:
        sub = json.loads(submission_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error": f"Invalid JSON: {exc}"}

    ranked = sub.get("ranked_ids")
    if not isinstance(ranked, list) or len(ranked) != len(expected_ids):
        return {"valid": False, "error": f"ranked_ids must be a list of length {len(expected_ids)}"}
    ranked_str = [str(x).strip() for x in ranked]
    if len(set(ranked_str)) != len(expected_ids) or set(ranked_str) != expected_set:
        return {"valid": False, "error": "ranked_ids must be an exact permutation of all candidate_ids"}

    # Best rank of any true winner (1-indexed)
    winner_ranks = [ranked_str.index(w) + 1 for w in winner_set]
    best_rank = min(winner_ranks)
    top1 = 1.0 if best_rank == 1 else 0.0
    top2 = 1.0 if best_rank <= 2 else 0.0
    mrr = 1.0 / float(best_rank)

    # Spearman between predicted desirability (N..1) and true direction-aligned experimental value
    n = len(expected_ids)
    pred_score = {cid: float(n - i) for i, cid in enumerate(ranked_str)}
    y_true_aligned = np.array(
        [(-float(c["y_true"]) if direction == "lower_better" else float(c["y_true"])) for c in cands],
        dtype=float,
    )
    y_pred_arr = np.array([pred_score[c["candidate_id"]] for c in cands], dtype=float)
    rho, _ = spearmanr(y_true_aligned, y_pred_arr)
    rho = 0.0 if not math.isfinite(float(rho)) else float(rho)

    primary = 0.50 * top1 + 0.30 * mrr + 0.20 * max(0.0, rho)
    return {
        "valid": True,
        "task_id": ans["task_id"],
        "endpoint": ans["endpoint"],
        "n_candidates": n,
        "n_winners": len(winner_set),
        "top1_predicted": ranked_str[0],
        "true_winners": sorted(winner_set),
        "best_winner_rank": best_rank,
        "top1_hit": top1,
        "top2_hit": top2,
        "mrr": round(mrr, 4),
        "spearman": round(rho, 4),
        "primary_score": round(primary, 4),
    }
