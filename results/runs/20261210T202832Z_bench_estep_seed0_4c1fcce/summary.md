# Run 20261210T202832Z_bench_estep_seed0_4c1fcce

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/bench_estep.py --seed 0 --iters 2 --stages equivalence,original,original_single,fast_cpu`
- **Code:** commit `4c1fcce7c159e45f2ff695d00eb28cf1484af8c3` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-10T20:28:32+00:00 / 2026-12-10T20:47:43+00:00 (1151.0 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `bench_estep.json` | 16043 | `b15dc8e30799a951…` | yes |
| `bench_estep.md` | 1091 | `c3066d01795d800d…` | yes |
| `log.txt` | 1946 | `41fe191657bd1589…` | yes |

## Last lines of log.txt

```
[bench] 80 training animals, 155 neurons, 248903 time points; torch=True gpu=False
[equivalence] cpu: {'ll_ref': [-5763156.038074855, -5684503.687281742, -5617670.272942885], 'll_got': [-5763156.038074862, -5684503.687281745, -5617670.2729428895], 'll_max_rel_diff': 1.292795223259762e-15, 'dynamics_weights_max_scaled_diff': 5.192085680217046e-14, 'dynamics_input_weights_max_scaled_diff': 4.249822715962637e-12, 'dynamics_cov_max_scaled_diff': 1.6142642778049776e-13, 'emissions_cov_max_scaled_diff': 2.2464420885418595e-13, 'offsets_max_scaled_diff': 1.4231671396913725e-14, 'init_means_max_scaled_diff': 4.282801202276926e-15, 'init_covs_max_scaled_diff': 2.886579864025407e-15, 'pass': True}
[original single process] iteration 1: 161.2 s
[original single process] iteration 2: 162.9 s
[fast cpu] iteration 1: 351.8 s
[fast cpu] iteration 2: 318.2 s
# Job (a): E-step equivalence and EM timing

Tolerances: log-likelihood relative 1e-08; parameters 1e-06 x max(1, max|theta|).

- equivalence cpu: pass = True, max rel LL diff = 1.29e-15

| implementation | s per EM iteration (80 animals) |
|---|---|
| original_single_process | 1606.4 |
| fast_cpu | 318.2 |

Estimates from `fast_cpu` (hours; sessions of 11.5 h):

| K | S | R | M0 h | total h | sessions |
|---|---|---|---|---|---|
| 25 | 20 | 40 | 17.7 | 2419.3 | 211 |
| 25 | 20 | 100 | 17.7 | 5468.3 | 476 |
| 25 | 50 | 40 | 17.7 | 2949.6 | 257 |
| 25 | 50 | 100 | 17.7 | 5998.6 | 522 |
| 50 | 20 | 40 | 17.7 | 4820.9 | 420 |
| 50 | 20 | 100 | 17.7 | 10918.9 | 950 |
| 50 | 50 | 40 | 17.7 | 5881.5 | 512 |
| 50 | 50 | 100 | 17.7 | 11979.4 | 1042 |
| 100 | 20 | 40 | 17.7 | 9624.2 | 837 |
| 100 | 20 | 100 | 17.7 | 21820.1 | 1898 |
| 100 | 50 | 40 | 17.7 | 11745.2 | 1022 |
| 100 | 50 | 100 | 17.7 | 23941.2 | 2082 |
| 200 | 20 | 40 | 17.7 | 19230.7 | 1673 |
| 200 | 20 | 100 | 17.7 | 43622.6 | 3794 |
| 200 | 50 | 40 | 17.7 | 23472.8 | 2042 |
| 200 | 50 | 100 | 17.7 | 47864.7 | 4163 |
```
