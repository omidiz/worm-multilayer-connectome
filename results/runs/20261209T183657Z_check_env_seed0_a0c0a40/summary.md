# Run 20261209T183657Z_check_env_seed0_a0c0a40

- **Status:** failed (exit code 1)
- **Command:** `python scripts/check_env.py --seed 0`
- **Code:** commit `a0c0a40cb15e0ff0c0ac07edf10e6f0c003e3cde` on `main`
- **Started / finished (UTC):** 2026-12-09T18:36:57+00:00 / 2026-12-09T18:37:05+00:00 (8.1 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) CPU @ 2.20GHz), 31.35 GB RAM, GPU: none; platform: Kaggle
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `check_env.json` | 1146 | `9be26bbc5c277847…` | yes |
| `log.txt` | 411 | `ff8cc4a7a9ce83b3…` | yes |

## Last lines of log.txt

```
{
  "blas_matmul": {
    "n": 2000,
    "seconds_1_thread": 0.5626081945999886,
    "seconds_4_threads": 0.2952853885999957,
    "speedup": 1.9053031958926963
  },
  "parallel_map": {
    "tasks": 16,
    "seconds_serial": 0.8702684380000392,
    "seconds_parallel": 1.1877757219999694,
    "speedup": 0.7326875115233763,
    "identical_results": false
  },
  "gpu": {
    "device": "cpu",
    "gpus": []
  }
}
```
