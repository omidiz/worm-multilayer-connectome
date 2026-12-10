# Run 20261210T195021Z_subsets_seed0_f7824d3

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/subsets.py --seed 0`
- **Code:** commit `f7824d3fe87cd0c9699f130183214d9f961d6cc4` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-10T19:50:21+00:00 / 2026-12-10T19:50:32+00:00 (11.5 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `log.txt` | 854 | `3c485ced001c7f89…` | yes |
| `subsets.json` | 1074710 | `35356851ef09b2c0…` | yes |
| `subsets_summary.json` | 666 | `ac4348af192a4513…` | yes |

## Last lines of log.txt

```
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
{
 "subsets_json_sha256": "35356851ef09b2c0507e3e14ecbf6367b4eda772ba802db5fbdd1192c8352d16",
 "sizes": {
  "ALL": 9987,
  "NOWIRE": 5603,
  "NODIRECT": 9092,
  "NOWIRE3": 3639
 },
 "model_neurons": 155,
 "test_animals": 30,
 "stimulated_neurons_in_test": 137,
 "events_per_pair_ALL": {
  "min": 1,
  "median": 3.0,
  "mean": 4.295183738860518,
  "max": 33,
  "frac_with_1": 0.1750275357965355,
  "frac_with_ge3": 0.6100931210573746
 },
 "metadata_definition_on_training_animals": {
  "pairs_valid_surrogate": 17780,
  "pairs_valid_real": 17778,
  "surrogate_only": 2,
  "real_only": 0
 },
 "ALLBOTH_UNCDIFF": "computed at unlock (need unc-31 data; deviation D3)"
}
```
