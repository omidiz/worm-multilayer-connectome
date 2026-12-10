# Run 20261210T211709Z_v2_power_released_seed0_1f9edca

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/v2_power_released.py --seed 0`
- **Code:** commit `1f9edca2561966a98f52fa49ee13a687747b47f9` on `claude/great-sagan-og79ta`
- **Started / finished (UTC):** 2026-12-10T21:17:09+00:00 / 2026-12-10T21:29:59+00:00 (769.3 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `log.txt` | 127839 | `70c1d5944550713b…` | yes |
| `v2_power_released.json` | 10738 | `20fe4fe2cfd957de…` | yes |
| `v2_power_released.md` | 1192 | `5ee7b3b2a3fca4db…` | yes |

## Last lines of log.txt

```
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: divide by zero encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in multiply
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
[v2-power] 80 training animals aligned to the released 154 neurons; device cpu
[v2-power] connectome_constrained: mean LL per observed value 0.64697
[v2-power] shuffled_constrained: mean LL per observed value 0.64409
[v2-power] fully_connected: mean LL per observed value 0.67635
# v2 draft planning analysis: predictive LL of released models on the 80 training animals

In-sample for the released models (D4); no fit; no test or unc-31 data.

Burn-in 60 samples; nats per observed value; 80 animals; 11855851 observed values.

| model | mean LL per observed value |
|---|---|
| connectome_constrained | 0.64697 |
| shuffled_constrained | 0.64409 |
| fully_connected | 0.67635 |

| difference | mean | SD (animals) | frac > 0 | mean/SD | SD_boot (30 animals) | MDE (S = inf) |
|---|---|---|---|---|---|---|
| wire | 0.00287 | 0.00556 | 0.800 | 0.52 | 0.00100 | 0.00310 |
| full | 0.02938 | 0.07185 | 0.950 | 0.41 | 0.01309 | 0.04034 |

Provisional SESOI = 0.1 x mean(wire) = 0.000287

| noise assumption | MDE / SESOI | power at SESOI |
|---|---|---|
| A_constant_noise_wire | 10.78 | 0.025 |
| A2_constant_noise_full | 140.49 | 0.013 |
| B_proportional_noise | 1.08 | 0.732 |

| released model | EM steps | iter to 90 % | 99 % | 99.9 % | gain last 10 iters per obs. value |
|---|---|---|---|---|---|
| connectome_constrained | 200 | 30 | 80 | 159 | 4.03e-04 |
| shuffled_constrained | 200 | 31 | 81 | 160 | 4.00e-04 |
| fully_connected | 200 | 32 | 93 | 169 | 6.07e-04 |
```
