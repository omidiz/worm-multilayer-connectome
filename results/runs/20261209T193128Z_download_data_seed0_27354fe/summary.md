# Run 20261209T193128Z_download_data_seed0_27354fe

- **Status:** ok (exit code 0)
- **Command:** `python scripts/download_data.py --seed 0`
- **Code:** commit `27354fe5ed36cd23a2f033e474f966fd9880cbc5` on `claude/project-status-review-qmn6y0` (**uncommitted changes**)
- **Started / finished (UTC):** 2026-12-09T19:31:28+00:00 / 2026-12-09T19:38:00+00:00 (392.4 s)
- **Hardware:** 4 CPU cores (Intel(R) Xeon(R) Processor @ 2.10GHz), 15.71 GB RAM, GPU: none; platform: Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39
- **Parallelism:** 1 process x 4 BLAS threads (4 cores); parallel_map uses 4 workers
- **Python:** /home/user/worm-multilayer-connectome/.venv/bin/python (clean venv)

## Outputs

| File | Bytes | SHA-256 | In git |
|---|---:|---|---|
| `log.txt` | 1982 | `167d4ad313cbdddf…` | yes |

## Last lines of log.txt

```
[ok  ] randi2023_wt/exported_data.tar.gz
[unpk] randi2023_wt/exported_data.tar.gz -> extracted/
[ok  ] randi2023_unc31/exported_data_unc31.tar.gz
[lock] randi2023_unc31: locked test data, not extracted
[ok  ] creamer2025_data/2025_creamer_lds.zip
[unpk] creamer2025_data/2025_creamer_lds.zip -> extracted/
[ok  ] creamer2025_code@bba43302d50a (clean checkout of the pinned commit)
[ok  ] ripoll2023_figshare_aggregate: 3 files checked against figshare_24187113_v2.json
[new ] ripoll2023_figshare_couples: 276 files (MD5 checked against the API); wrote figshare_24187119_v3.json
[ok  ] ripoll2023_figshare_neurons: 1 files checked against figshare_24187104_v1.json
[ok  ] ripoll2023_repo/LICENSE
[ok  ] ripoll2023_repo/Adjacency matrices for networks/08062023_monoamine_connectome.csv
[ok  ] ripoll2023_repo/Scripts & data/05062023_Ligand-receptor-interactions_Mon_from_Barry_Bentley.csv
[ok  ] ripoll2023_repo/Scripts & data/20230602_Ligand_receptors_interactions_all_EC50_explicit_500nM.csv
[ok  ] ripoll2023_repo/Scripts & data/072022_anatomical_class.csv
[ok  ] ripoll2023_repo/Scripts & data/26012022_num_neuronID.txt
[ok  ] ripoll2023_repo/Scripts & data/30072020_CENGEN_threshold4_expression_NPP_NPR_MR_LGC_allneurons.csv
[ok  ] ripoll2023_repo/Scripts & data/Run_all_analysis_from_paper.m
[ok  ] fenyves2020/S1_Data.xlsx
[ok  ] fenyves2020/S5_Data.xlsx
[ok  ] fenyves2020/S1_Table.xlsx
[ok  ] wang2024/elife-95402-supp1-v1.xlsx
[ok  ] wang2024/elife-95402-supp2-v1.xlsx
[ok  ] pereira2015/elife-12432-v2.xml
[ok  ] cengen2021/021821_stringent_threshold4.csv
[dyn ] beets2023/PMC7615250_supplementary.zip: rebuilt by the server per request; its members are verified instead
[ok  ] beets2023/extracted/EMS189789-supplement-Document_S1__Figures_S1_S12___Table_S1.pdf
[ok  ] beets2023/extracted/EMS189789-supplement-Data_S1.zip
[ok  ] randi2023_paper/PMC10632145.xml

all 303 entries verified; manifest: /home/user/worm-multilayer-connectome/data/celegans/download_manifest.json
```
