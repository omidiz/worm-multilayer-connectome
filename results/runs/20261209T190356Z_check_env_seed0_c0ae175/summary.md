# Run 20261209T190356Z_check_env_seed0_c0ae175

- **Status:** ok (exit code 0)
- **Command:** `python scripts/check_env.py --seed 0`
- **Code:** commit `c0ae17536af69eca74f3431dcf749a23ac6c0cac` on `main`
- **Started / finished (UTC):** 2026-12-09T19:03:56+00:00 / 2026-12-09T19:04:05+00:00 (9.6 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) CPU @ 2.20GHz), 31.35 GB RAM, GPU: none; platform: Kaggle
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /tmp/worm-venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `check_env.json` | 1275 | `bbb25e825edecfac…` | yes |
| `log.txt` | 1560 | `50292435946af9d4…` | yes |

## Last lines of log.txt

```
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
Error in sitecustomize; set PYTHONVERBOSE for traceback:
ModuleNotFoundError: No module named 'wrapt'
{
  "blas_matmul": {
    "n": 2000,
    "seconds_1_thread": 0.5619162727999537,
    "seconds_4_threads": 0.2862758564000615,
    "speedup": 1.9628489802321767
  },
  "parallel_map": {
    "tasks": 32,
    "seconds_serial": 1.8663748559997657,
    "seconds_parallel": 1.3340250050000577,
    "speedup": 1.3990553767766032,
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
