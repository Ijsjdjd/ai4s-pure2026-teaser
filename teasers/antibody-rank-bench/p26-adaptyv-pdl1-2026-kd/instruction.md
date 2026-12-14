# De Novo Protein Binder Quantitative Kinetic KD Ranking (Human PD-L1)

You are a computational antibody scientist tasked with predicting experimental rankings for `p26-adaptyv-pdl1-2026-kd` without performing new wet-lab measurements.

## Task Files
Read `/workspace/public/experiment.md`, `/workspace/public/protocol.json`, and `/workspace/public/targets.csv`.

## Rules
- You may write and execute code, run biophysical descriptors, or analyze sequences/structures available in your environment.
- Do **not** search for, access, or retrieve the original experimental dataset or study results.

## Required Output
Write a single valid JSON file to `/logs/artifacts/rankings.json`:

```json
{
  "rankings": {"g1": ["<item_id_rank_1>", "..."]}
}
```

- `"g1"`: exact permutation of all **186** `item_id` values in group `g1`, ordered from **rank 1 (lowest `kinetic_kd_nm`)** to **rank 186**.
- No duplicate JSON keys, no `NaN`/`Infinity`, no missing or extra IDs.
