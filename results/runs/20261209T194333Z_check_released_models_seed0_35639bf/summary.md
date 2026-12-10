# Run 20261209T194333Z_check_released_models_seed0_35639bf

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/check_released_models.py --seed 0`
- **Code:** commit `35639bfc6b3a7f225bdfb1ce19cdfca279ff2b7a` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-09T19:43:33+00:00 / 2026-12-09T19:51:13+00:00 (459.8 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.10GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `log.txt` | 127349 | `2caf58465fbccddf…` | yes |
| `released_models.json` | 75072 | `18fde2b878708d14…` | yes |

## Last lines of log.txt

```
  tau = np.exp(p[:num_exp])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: overflow encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:131: RuntimeWarning: overflow encountered in exp
  tau = np.exp(p[:num_exp])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: overflow encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: overflow encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: divide by zero encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:133: RuntimeWarning: overflow encountered in exp
  amp = np.exp(p[amp_ind_start:])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in multiply
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: divide by zero encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:133: RuntimeWarning: overflow encountered in exp
  amp = np.exp(p[amp_ind_start:])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in multiply
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:133: RuntimeWarning: overflow encountered in exp
  amp = np.exp(p[amp_ind_start:])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: divide by zero encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in divide
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
/home/user/worm-multilayer-connectome/data/celegans/creamer2025_code/loading_utilities.py:138: RuntimeWarning: invalid value encountered in multiply
  exponential = exponential + amp[ex] * np.exp(-t[:, None] / tau[ex])
released models were NOT fitted on the preregistered training split (neuron sets differ)
  connectome_constrained: ours 155 vs released 154; only ours [np.str_('AIBL'), np.str_('IL2R'), np.str_('RIFL'), np.str_('SABVL')]; only released [np.str_('AVBR'), np.str_('IL2L'), np.str_('RMGL')]
  fully_connected: ours 155 vs released 154; only ours [np.str_('AIBL'), np.str_('IL2R'), np.str_('RIFL'), np.str_('SABVL')]; only released [np.str_('AVBR'), np.str_('IL2L'), np.str_('RMGL')]
  shuffled_constrained: ours 155 vs released 154; only ours [np.str_('AIBL'), np.str_('IL2R'), np.str_('RIFL'), np.str_('SABVL')]; only released [np.str_('AVBR'), np.str_('IL2L'), np.str_('RMGL')]
  mask approximation on our split: only approx [], only exact []
  closest split by mask approximation: start 0.000, diff ['IL2R', 'RMFL'] / [np.str_('RID'), np.str_('RIS')]
wrote /home/user/worm-multilayer-connectome/results/runs/20261209T194333Z_check_released_models_seed0_35639bf/released_models.json
```
