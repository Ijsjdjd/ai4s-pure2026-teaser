# Co-Crystal Single-Point (k=1) CDR Deep Mutational Scan — Binding KD (Human PD-L1, Panel AB02)

You are a computational antibody scientist tasked with predicting experimental rankings for `p26-spid-ab02-pdl1-kd-k1` without performing new wet-lab measurements.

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

- `"g1"`: exact permutation of all **492** `item_id` values in group `g1`, ordered from **rank 1 (lowest `single_molecule_kd_nm`)** to **rank 492**.
- No duplicate JSON keys, no `NaN`/`Infinity`, no missing or extra IDs.
