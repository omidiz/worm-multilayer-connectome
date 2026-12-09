# Run 20261209T185051Z_check_env_seed0_dcb5489

- **Status:** ok (exit code 0)
- **Command:** `python scripts/check_env.py --seed 0`
- **Code:** commit `dcb5489d6be6c73d462c8327f49eceb1ecebce8b` on `main`
- **Started / finished (UTC):** 2026-12-09T18:50:51+00:00 / 2026-12-09T18:51:01+00:00 (10.1 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) CPU @ 2.20GHz), 31.35 GB RAM, GPU: none; platform: Kaggle
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `check_env.json` | 1274 | `90b438e6c799fc66…` | yes |
| `log.txt` | 539 | `3037166298b6ed9b…` | yes |

## Last lines of log.txt

```
{
  "blas_matmul": {
    "n": 2000,
    "seconds_1_thread": 0.5500054789999922,
    "seconds_4_threads": 0.2866326613999718,
    "speedup": 1.9188513839059875
  },
  "parallel_map": {
    "tasks": 32,
    "seconds_serial": 1.9351757360000192,
    "seconds_parallel": 1.4493505689999893,
    "speedup": 1.335201970724885,
    "identical_results": true,
    "max_relative_difference": 0.0,
    "note": "parallel includes process start-up; serial runs in the already started process"
  },
  "gpu": {
    "device": "cpu",
    "gpus": []
  }
}
```
