#!/usr/bin/env python3
"""Standalone offline verifier for ms2-elucid-bench Suite B (De Novo MS2)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ms2_elucid_bench.grader import grade_denovo_ms2

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--submission", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    rep = grade_denovo_ms2(Path(args.root) / "answers.json", Path(args.submission))
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    (out / "grade_report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))
    if not rep.get("valid"): sys.exit(2)

if __name__ == "__main__":
    main()
