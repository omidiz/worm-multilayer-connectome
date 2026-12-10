# Run 20261210T194440Z_build_layers_seed0_24e2dda

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/build_layers.py --seed 0 --draws 50`
- **Code:** commit `24e2dda2f54035ba8a83fef623138feaccc99c70` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-10T19:44:40+00:00 / 2026-12-10T19:44:50+00:00 (10.1 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `large/layers_real.npz` | 48581 | `519840bcd2869828…` | no |
| `layers.json` | 13647 | `6da917ce0f9fad5f…` | yes |
| `layers.md` | 1861 | `538c792120ed2059…` | yes |
| `log.txt` | 2802 | `6ae46be00739e132…` | yes |

## Last lines of log.txt

```
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
/home/user/worm-multilayer-connectome/.venv/lib/python3.13/site-packages/openpyxl/worksheet/_reader.py:329: UserWarning: Unknown extension is not supported and will be removed
  warn(msg)
# Static layers on the model's neuron set

Neurons: 155.

Published-file checks (302 neurons): {'peptide_short_equals_published_per_couple': True, 'peptide_mid_equals_published_per_couple': True, 'peptide_long_equals_published_per_couple': True, 'monoamine_sum_equals_published_aggregate': True}

Wired: {'mask_nonzero_incl_diagonal': 2173, 'chemical_offdiag': 1602, 'gap_pairs_offdiag_directed': 632, 'range_mask_coverage': {'short': 0.7279500520291363, 'mid': 1.0, 'long': 1.0}, 'mid_equals_long_on_model_set': True}

Signs: {'constrained': 418, 'plus': 284, 'minus': 134, 'chemical_offdiag': 1602, 'chemical_with_gap': 216}

| Layer | couples | gains kept | non-zero entries | density | dropped couples |
|---|---|---|---|---|---|
| peptide_short | 92 | 86 | 8705 | 0.3647 | NLP-12:CKR-1, NLP-12:CKR-2, FLP-23:DMSR-7, NLP-17:NPR-37, NLP-13:NPR-41, NLP-17:NPR-43 |
| peptide_mid | 92 | 88 | 12073 | 0.5058 | NLP-12:CKR-1, NLP-12:CKR-2, FLP-23:DMSR-7, NLP-13:NPR-41 |
| peptide_long | 92 | 88 | 12073 | 0.5058 | NLP-12:CKR-1, NLP-12:CKR-2, FLP-23:DMSR-7, NLP-13:NPR-41 |
| monoamine | 14 | 14 | 787 | 0.0330 |  |
| monoamine_wang | 14 | 14 | 1208 | 0.0506 |  |

| Null layer | draws | acceptance rate | max attempts | nnz ratio | empty couples (mean / max) | degree corr in / out |
|---|---|---|---|---|---|---|
| peptide_short | 50 | 1.000 | 1 | 0.960–1.036 | 0.00 / 0 | 0.21 / 0.56 |
| peptide_mid | 50 | 1.000 | 1 | 1.010–1.027 | 0.00 / 0 | -0.01 / 0.02 |
| peptide_long | 50 | 1.000 | 1 | 1.010–1.027 | 0.00 / 0 | -0.01 / 0.02 |
| monoamine | 50 | 0.052 | 74 | 1.006–1.050 | 0.00 / 0 | 0.02 / 0.02 |
| monoamine_wang | 50 | 0.036 | 185 | 1.021–1.050 | 0.00 / 0 | 0.01 / 0.06 |
| sign | 50 | 1 | 1 | — | — | same sign as real: 0.56 |

Free parameters: M0 9458, M1 9458, M1-shuf 9458, M2s 9544, M2m 9546, M2l 9546, M3 9558, MA1 9472, M3w 9558


```
