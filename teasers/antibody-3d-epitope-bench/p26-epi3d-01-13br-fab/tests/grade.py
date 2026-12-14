#!/usr/bin/env python3
"""Deterministic Verifier for Pure-2026 Independent-Monomer 3D Epitope Docking Tasks."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np


def roc_auc_score_exact(y_true: np.ndarray, y_score: np.ndarray) -> float:
    pos = y_true == 1
    neg = y_true == 0
    n_pos, n_neg = int(pos.sum()), int(neg.sum())
    if n_pos == 0 or n_neg == 0:
        return 0.5
    # Rank-based exact Mann-Whitney U (handles ties fairly via average rank)
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=float)
    s_sorted = y_score[order]
    i = 0
    while i < len(s_sorted):
        j = i
        while j + 1 < len(s_sorted) and s_sorted[j + 1] == s_sorted[i]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_r
        i = j + 1
    sum_pos_ranks = float(ranks[pos].sum())
    return (sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def average_precision_exact(y_true: np.ndarray, y_score: np.ndarray) -> float:
    n_pos = int((y_true == 1).sum())
    if n_pos == 0:
        return 0.0
    order = np.argsort(-y_score, kind="mergesort")
    y_ord = y_true[order]
    tp = np.cumsum(y_ord)
    prec = tp / np.arange(1, len(y_ord) + 1)
    return float((prec * y_ord).sum() / n_pos)


def f1_and_centroid(pred_ids: list[int], true_set: set[int], ca_coords: dict[str, list[float]]) -> dict[str, float]:
    pset = set(pred_ids)
    tp = len(pset & true_set)
    prec = tp / len(pset) if pset else 0.0
    rec = tp / len(true_set) if true_set else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    true_pts = np.array([ca_coords[str(i)] for i in sorted(true_set)], dtype=float)
    pred_pts = np.array([ca_coords[str(i)] for i in sorted(pset) if str(i) in ca_coords], dtype=float)
    cent_err = float(np.linalg.norm(pred_pts.mean(axis=0) - true_pts.mean(axis=0))) if len(pred_pts) else 999.0
    return {"f1": round(f1, 4), "precision": round(prec, 4), "recall": round(rec, 4), "tp": tp, "n_pred": len(pset), "centroid_err_A": round(cent_err, 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--submission", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    ans = json.loads((Path(args.root) / "answers.json").read_text(encoding="utf-8"))
    n_ag = int(ans["n_antigen_residues"])
    true_set = set(int(x) for x in ans["epitope_res_ids"])
    ca_coords = ans["antigen_ca_coords"]

    def fail(msg: str) -> None:
        rep = {"task_id": ans["task_id"], "valid": False, "error": msg, "rl_reward": 0.0, "all_gate_pass": False}
        (out_dir / "grade_report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        (out_dir / "reward.txt").write_text("0.0\n", encoding="utf-8")
        print(json.dumps(rep))

    try:
        sub = json.loads(Path(args.submission).read_text(encoding="utf-8"))
    except Exception as e:
        return fail(f"invalid_json:{e}")

    if not isinstance(sub, dict) or "residue_scores" not in sub or "top_poses" not in sub:
        return fail("missing_required_keys:residue_scores,top_poses")

    # Validate residue_scores (must cover ALL 1..n_ag exactly once with finite floats)
    rs = sub["residue_scores"]
    if not isinstance(rs, list) or len(rs) != n_ag:
        return fail(f"residue_scores_len:{len(rs) if isinstance(rs, list) else -1}!={n_ag}")
    score_map: dict[int, float] = {}
    for row in rs:
        if not isinstance(row, dict) or "res_id" not in row or "score" not in row:
            return fail("bad_residue_score_entry")
        rid = int(row["res_id"])
        sc = float(row["score"])
        if not (1 <= rid <= n_ag) or rid in score_map or not math.isfinite(sc):
            return fail(f"invalid_res_id_or_score:{rid}:{sc}")
        score_map[rid] = sc

    y_true = np.array([1 if i in true_set else 0 for i in range(1, n_ag + 1)], dtype=int)
    y_score = np.array([score_map[i] for i in range(1, n_ag + 1)], dtype=float)
    roc_auc = roc_auc_score_exact(y_true, y_score)
    pr_auc = average_precision_exact(y_true, y_score)
    top20 = set(np.argsort(-y_score, kind="mergesort")[:20] + 1)
    top20_rec = len(top20 & true_set) / len(true_set)

    # Validate top_poses (1..5 poses, each 6..40 valid unique antigen residue IDs)
    poses = sub["top_poses"]
    if not isinstance(poses, list) or not (1 <= len(poses) <= 5):
        return fail("top_poses_must_have_1_to_5_entries")
    pose_metrics = []
    for p in poses:
        if not isinstance(p, dict) or "epitope_res_ids" not in p:
            return fail("bad_pose_entry")
        ids = [int(x) for x in p["epitope_res_ids"]]
        if len(set(ids)) != len(ids) or not (6 <= len(ids) <= 40) or any(not (1 <= x <= n_ag) for x in ids):
            return fail(f"invalid_pose_res_ids:len={len(ids)}")
        pose_metrics.append(f1_and_centroid(ids, true_set, ca_coords))

    top1 = pose_metrics[0]
    best5_f1 = max(m["f1"] for m in pose_metrics)
    best5_cent = min(m["centroid_err_A"] for m in pose_metrics)

    # Eval Multi-Gate (diagnostic/strict): Top-1 F1 >= 0.30 AND Top-1 Centroid <= 10.0A AND ROC-AUC >= 0.70
    gate_f1 = top1["f1"] >= 0.30
    gate_cent = top1["centroid_err_A"] <= 10.0
    gate_auc = roc_auc >= 0.70
    all_gate = gate_f1 and gate_cent and gate_auc

    # Continuous dense RLVR reward in [0, 1] (never sparse 0/1!)
    cent_score = math.exp(-top1["centroid_err_A"] / 15.0)
    rl_reward = round(0.40 * top1["f1"] + 0.25 * best5_f1 + 0.20 * max(0.0, 2.0 * roc_auc - 1.0) + 0.15 * cent_score, 4)

    rep = {
        "task_id": ans["task_id"],
        "valid": True,
        "n_antigen_residues": n_ag,
        "n_true_epitope": len(true_set),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "top20_recall": round(top20_rec, 4),
        "top1_f1": top1["f1"],
        "top1_precision": top1["precision"],
        "top1_recall": top1["recall"],
        "top1_centroid_err_A": top1["centroid_err_A"],
        "top5_best_f1": round(best5_f1, 4),
        "top5_best_centroid_err_A": round(best5_cent, 3),
        "gates": {"top1_f1_ge_0.30": gate_f1, "top1_centroid_le_10A": gate_cent, "roc_auc_ge_0.70": gate_auc},
        "all_gate_pass": all_gate,
        "rl_reward": rl_reward,
        "poses": pose_metrics,
    }
    (out_dir / "grade_report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (out_dir / "reward.txt").write_text(f"{rl_reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
