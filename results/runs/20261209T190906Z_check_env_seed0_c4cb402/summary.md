# Run 20261209T190906Z_check_env_seed0_c4cb402

- **Status:** ok (exit code 0)
- **Command:** `python scripts/check_env.py --seed 0`
- **Code:** commit `c4cb402a57aa39104a116f71cbbb67e0962322a0` on `main`
- **Started / finished (UTC):** 2026-12-09T19:09:06+00:00 / 2026-12-09T19:09:16+00:00 (9.6 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) CPU @ 2.20GHz), 31.35 GB RAM, GPU: none; platform: Kaggle
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /tmp/worm-venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `check_env.json` | 1274 | `c2eff1ffb8171c8f…` | yes |
| `log.txt` | 539 | `b4d490c6cdc99a40…` | yes |

## Last lines of log.txt

```
{
  "blas_matmul": {
    "n": 2000,
    "seconds_1_thread": 0.5528706547999718,
    "seconds_4_threads": 0.281698618000064,
    "speedup": 1.9626317612954924
  },
  "parallel_map": {
    "tasks": 32,
    "seconds_serial": 1.8764252050000323,
    "seconds_parallel": 1.3185057919999963,
    "speedup": 1.4231452120917476,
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
