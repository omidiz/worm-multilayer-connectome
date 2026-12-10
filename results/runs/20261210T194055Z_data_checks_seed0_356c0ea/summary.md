# Run 20261210T194055Z_data_checks_seed0_356c0ea

- **Status:** ok (exit code 0)
- **Command:** `python scripts/phase2/data_checks.py --seed 0`
- **Code:** commit `356c0ea14437d2452349ad707d3a1ece1f78908d` on `claude/project-status-review-qmn6y0`
- **Started / finished (UTC):** 2026-12-10T19:40:55+00:00 / 2026-12-10T19:41:02+00:00 (7.0 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.30GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `data_checks.json` | 10837 | `97999f257e926f59…` | yes |
| `data_checks.md` | 3397 | `bbca24624a3fdd12…` | yes |
| `log.txt` | 3586 | `9f99360d653f9859…` | yes |

## Last lines of log.txt

```
| Peptide (92 couples): expresses >= 1 peptide gene | 151 / 155 |
| Peptide (92 couples): expresses >= 1 receptor gene | 151 / 155 |
| Monoamine (Pereira, as Ripoll): releases >= 1 monoamine | 12 / 155 |
| Monoamine (Wang 2024, synthesis or uptake): uses >= 1 monoamine | 17 / 155 |
| Monoamine: expresses >= 1 of the 14 receptors | 145 / 155 |
| Ripoll anatomy table (range masks) | 155 / 155 |
| CeNGEN threshold-4 table (Ripoll, per neuron) | 155 / 155 |

Chemical edges (off-diagonal): 1602; EleganSign prediction of these edges: missing: 568, no pred: 451, +: 325, -: 159, complex: 99

## Peptide layer (Ripoll-Sanchez 08062023)

| Range | sum = aggregate | = long x mask | density file | density 01022024 | paper |
|---|---|---|---|---|---|
| short | True | True | 0.3444 | 0.3437 | 0.3437 |
| mid | True | True | 0.4439 | 0.4428 | 0.4429 |
| long | True | True | 0.5926 | 0.5873 |  |

Couple order vs CeNGEN gene ids: {'both equal': 77, 'gene id unmapped': 15}

## Monoamine layer

- Rebuild with all Pereira 5-HT neurons: equal = False (665 entries differ).
- Rebuild without AIM, RIH, VC4, VC5 as 5-HT senders: equal = True.
- Published file: {'nonzero_entries': 2881, 'nonzero_offdiagonal': 2866, 'diagonal_nonzero': 15, 'density_dir_offdiag_over_N(N-1)': 0.0315, 'all_nonzero_over_N(N-1)': 0.0317, 'all_nonzero_over_N2': 0.0316, 'max_couples_per_pair': 3, 'paper_density': 0.0236, 'paper_density_as_edges': 2145.3}
- Density by monoamine subset: {'Ser': 0.0102, 'DA': 0.0153, 'Oct': 0.0027, 'Tyr': 0.0034, 'Ser+DA': 0.0255, 'Ser+Oct': 0.0128, 'Ser+Tyr': 0.0135, 'DA+Oct': 0.018, 'DA+Tyr': 0.0187, 'Oct+Tyr': 0.006, 'Ser+DA+Oct': 0.0282, 'Ser+DA+Tyr': 0.0289, 'Ser+Oct+Tyr': 0.0162, 'DA+Oct+Tyr': 0.0214, 'Ser+DA+Oct+Tyr': 0.0315}

## EleganSign

- Pairs by source: {'S1 (WormWiring)': 3638, 'S5 (Varshney 2011)': 210, 'S5 (Cook 2019)': 121}
- Predictions: {'no pred': 1543, '+': 1452, 'complex': 507, '-': 467}
- Conflicts between sheets (S1 kept): [{'pair': 'ADFR->AIYR', 'kept': 'S1 (WormWiring) +', 'other': 'S5 (Varshney 2011) complex'}, {'pair': 'ALNR->ADER', 'kept': 'S1 (WormWiring) +', 'other': 'S5 (Varshney 2011) no pred'}, {'pair': 'IL2L->ADEL', 'kept': 'S1 (WormWiring) +', 'other': 'S5 (Varshney 2011) no pred'}, {'pair': 'IL2R->ADER', 'kept': 'S1 (WormWiring) +', 'other': 'S5 (Varshney 2011) no pred'}]

## Names

- Creamer data labels not standard: []
- Creamer anatomy cell_ids: {'n': 300, 'not_standard': [], 'missing_of_302': ['CANL', 'CANR']}
- Randi export raw labels (not used; Creamer's copy is cleaned): 146 distinct non-standard labels (e.g. class-level or uncertain: ['merge', 'RIG', 'target', 'AMso', 'RMDD', 'CEPV', 'AWCOFF', 'IL1V', 'IL2D', 'SMDD', 'AMSoL', 'SAAD']); full list in JSON.


```
