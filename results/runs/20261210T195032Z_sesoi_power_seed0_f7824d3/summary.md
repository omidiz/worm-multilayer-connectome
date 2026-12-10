# Run 20261210T195032Z_sesoi_power_seed0_f7824d3

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/sesoi_power.py --seed 0`
- **Code:** commit `f7824d3fe87cd0c9699f130183214d9f961d6cc4` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-10T19:50:32+00:00 / 2026-12-10T20:07:06+00:00 (993.7 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `log.txt` | 4039 | `2dc997e38a5adaf9…` | yes |
| `per_split.json` | 81611 | `2cf16f814997f23a…` | yes |
| `power.json` | 3935 | `03b7f5f6bb3f09f5…` | yes |
| `sesoi.json` | 736 | `ed150d50cb833f0b…` | yes |

## Last lines of log.txt

```
 "sesoi": {
  "P1": 0.023250571750361562,
  "P2": 0.021439929973506935,
  "P3": 0.021439929973506935,
  "P4": 0.1
 },
 "r_rep_train": {
  "ALL": 0.23250571750361562,
  "NOWIRE": 0.21439929973506933
 },
 "MDE": {
  "P1": {
   "20": 0.0963,
   "50": 0.0957
  },
  "P2": {
   "20": 0.1133,
   "50": 0.1126
  },
  "P3": {
   "20": 0.1133,
   "50": 0.1126
  }
 },
 "MDE/SESOI": {
  "P1": {
   "20": 4.14,
   "50": 4.12
  },
  "P2": {
   "20": 5.29,
   "50": 5.25
  },
  "P3": {
   "20": 5.29,
   "50": 5.25
  }
 }
}
wrote /home/user/worm-multilayer-connectome/results/prereg/sesoi.json /home/user/worm-multilayer-connectome/results/prereg/power.json
```
