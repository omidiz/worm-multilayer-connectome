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
