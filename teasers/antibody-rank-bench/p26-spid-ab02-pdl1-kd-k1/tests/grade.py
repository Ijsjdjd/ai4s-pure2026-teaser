#!/usr/bin/env python3
"""SPU-grade deterministic verifier with Decimal Spearman, well-separated pair accuracy, and anti-cheat checks."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from decimal import Decimal
from pathlib import Path


class TaskError(ValueError):
    pass


class SubmissionError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique_object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise SubmissionError(f"duplicate_json_key:{k}")
        out[k] = v
    return out


def load_strict_json(path: Path):
    def reject_constant(val):
        raise SubmissionError(f"nonfinite_json_constant:{val}")

    raw = path.read_bytes()
    if not raw.strip():
        raise SubmissionError("empty_submission")
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except UnicodeDecodeError as exc:
        raise SubmissionError(f"invalid_utf8:{exc}") from exc
    except json.JSONDecodeError as exc:
        raise SubmissionError(f"invalid_json:{exc}") from exc


def average_ranks(values: list[Decimal]) -> list[float]:
    n = len(values)
    if n < 2 or any(not v.is_finite() for v in values):
        raise TaskError("invalid_measurements")
    order = sorted(range(n), key=values.__getitem__)
    ranks = [0.0] * n
    start = 0
    while start < n:
        stop = start + 1
        while stop < n and values[order[stop]] == values[order[start]]:
            stop += 1
        mean_rank = (start + 1 + stop) / 2.0
        for idx in order[start:stop]:
            ranks[idx] = mean_rank
        start = stop
    return ranks


def score_group(items: list[dict], predicted_order: list[str], direction: str, sep_mode: str) -> dict:
    if not isinstance(predicted_order, list) or any(not isinstance(x, str) for x in predicted_order):
        raise SubmissionError("group_ranking_must_be_string_list")
    expected_ids = [it["item_id"] for it in items]
    if len(predicted_order) != len(expected_ids) or len(set(predicted_order)) != len(expected_ids) or set(predicted_order) != set(expected_ids):
        raise SubmissionError("ranking_not_exact_permutation")

    pos_map = {item_id: idx for idx, item_id in enumerate(predicted_order)}
    pred_ranks = [float(pos_map[it["item_id"]] + 1) for it in items]

    raw_vals = [Decimal(str(it["value_exact"])) for it in items]
    if direction == "lower_first":
        true_ranks = average_ranks(raw_vals)
    elif direction == "higher_first":
        true_ranks = average_ranks([-v for v in raw_vals])
    else:
        raise TaskError(f"unknown_direction:{direction}")

    n = len(items)
    mx = sum(true_ranks) / n
    my = sum(pred_ranks) / n
    dx = [a - mx for a in true_ranks]
    dy = [b - my for b in pred_ranks]
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    rho = sum(a * b for a, b in zip(dx, dy)) / den if den > 0 else 0.0
    rho = min(1.0, max(-1.0, rho))

    total_pairs = 0
    correct_pairs = 0
    sep_pairs = 0
    sep_correct = 0
    for i in range(n):
        for j in range(i + 1, n):
            vi, vj = raw_vals[i], raw_vals[j]
            if vi == vj:
                continue
            total_pairs += 1
            pi, pj = pred_ranks[i], pred_ranks[j]
            true_i_first = (vi < vj) if direction == "lower_first" else (vi > vj)
            pred_i_first = pi < pj
            if true_i_first == pred_i_first:
                correct_pairs += 1
            is_sep = False
            if sep_mode == "fold_2x" and vi > 0 and vj > 0:
                is_sep = (max(vi, vj) / min(vi, vj)) >= Decimal("2.0")
            elif sep_mode == "diff_1.0":
                is_sep = abs(vi - vj) >= Decimal("1.0")
            if is_sep:
                sep_pairs += 1
                if true_i_first == pred_i_first:
                    sep_correct += 1

    # Top-5 precision for developable_binder tier when present
    top5_dev_precision = None
    if any("tier" in it for it in items):
        tier_map = {it["item_id"]: it.get("tier") for it in items}
        k = min(5, n)
        top5_dev_precision = round(sum(1 for cid in predicted_order[:k] if tier_map[cid] == "developable_binder") / k, 4)

    return {
        "spearman": round(rho, 6),
        "pair_accuracy": round(correct_pairs / total_pairs, 6) if total_pairs else 0.0,
        "well_separated_pair_accuracy": round(sep_correct / sep_pairs, 6) if sep_pairs else None,
        "well_separated_pairs": sep_pairs,
        "top5_developable_precision": top5_dev_precision,
        "n_items": n,
    }


def verify_hashes(root: Path) -> None:
    hash_file = root / "scoring_hashes.json"
    if not hash_file.exists():
        raise TaskError("missing_scoring_hashes")
    expected = json.loads(hash_file.read_text(encoding="utf-8"))
    for rel, exp_hash in expected.items():
        p = root / rel
        if not p.exists():
            raise TaskError(f"missing_verified_file:{rel}")
        if sha256_file(p) != exp_hash:
            raise TaskError(f"hash_mismatch:{rel}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--submission", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    verify_hashes(args.root)
    answers = json.loads((args.root / "answers.json").read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)

    try:
        if not args.submission.exists():
            raise SubmissionError("submission_file_not_found")
        sub = load_strict_json(args.submission)
        if not isinstance(sub, dict) or "rankings" not in sub or not isinstance(sub["rankings"], dict):
            raise SubmissionError("submission_must_contain_rankings_object")
        expected_groups = {g["group_id"] for g in answers["groups"]}
        if set(sub["rankings"].keys()) != expected_groups:
            raise SubmissionError("group_ids_mismatch")

        group_results = {}
        weighted_sum = 0.0
        total_weight = 0.0
        above_chance_all = True
        for g in answers["groups"]:
            gid = g["group_id"]
            res = score_group(g["items"], sub["rankings"][gid], g["direction"], g.get("sep_mode", "fold_2x"))
            res["chance_threshold_95"] = g["chance_threshold_95"]
            res["above_chance"] = res["spearman"] > g["chance_threshold_95"]
            if not res["above_chance"]:
                above_chance_all = False
            group_results[gid] = res
            w = float(g.get("weight", 1.0))
            weighted_sum += w * res["spearman"]
            total_weight += w

        final_score = round(weighted_sum / total_weight, 6) if total_weight > 0 else 0.0
        report = {
            "task_id": answers["task_id"],
            "task_version": answers["task_version"],
            "valid": True,
            "score": final_score,
            "above_chance": above_chance_all,
            "groups": group_results,
        }
        (args.output / "reward.txt").write_text(f"{final_score}\n", encoding="utf-8")
        (args.output / "grade_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    except SubmissionError as exc:
        report = {
            "task_id": answers["task_id"],
            "task_version": answers["task_version"],
            "valid": False,
            "error": str(exc),
            "score": 0.0,
        }
        (args.output / "reward.txt").write_text("0.0\n", encoding="utf-8")
        (args.output / "grade_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
