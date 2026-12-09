# Run 20261209T185957Z_check_env_seed0_1d7e72a

- **Status:** ok (exit code 0)
- **Command:** `python scripts/check_env.py --seed 0`
- **Code:** commit `1d7e72a9feec12cdd596d56061418bc63da73676` on `main`
- **Started / finished (UTC):** 2026-12-09T18:59:57+00:00 / 2026-12-09T19:00:06+00:00 (9.6 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) CPU @ 2.20GHz), 31.35 GB RAM, GPU: none; platform: Kaggle
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /tmp/worm-venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `check_env.json` | 1275 | `28fe9fb98011d61f…` | yes |
| `log.txt` | 1560 | `4ceded90c81db624…` | yes |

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
    "seconds_1_thread": 0.5603290326000205,
    "seconds_4_threads": 0.28638755740003036,
    "speedup": 1.9565411210143626
  },
  "parallel_map": {
    "tasks": 32,
    "seconds_serial": 1.9034076249999998,
    "seconds_parallel": 1.3424656090001008,
    "speedup": 1.417844607891074,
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
