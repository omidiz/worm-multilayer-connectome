# data/

Raw downloads only. This folder is gitignored (except this file) and is never
redistributed. Re-create its contents, with every file checked against the
SHA-256 (or figshare MD5) recorded in `src/data/celegans/sources.py`:

```bash
python scripts/download_data.py
```

Override the location with the environment variable `WORM_DATA_DIR`. The
manifest of what was downloaded (path, bytes, SHA-256) is written to
`data/celegans/download_manifest.json`; `data/celegans/derived/` holds local
caches that scripts re-create on demand (never a data source).

Neuron names are converted to one standard (Creamer et al.'s: `AVAL`, `IL2DR`,
motor neurons without zero padding `AS1`, `VC4`) by
`src/data/celegans/names.py`; the reference list of 302 neurons is
Ripoll-Sánchez et al.'s `26012022_num_neuronID.txt`.

## Datasets (`data/celegans/<key>/`)

Stage and sex are given only where the source states them (text checked
2026-12-09/10); "not stated" means we did not find it in the text we read.

| Key | What | Version / checksum | Licence | Citation | Stage, sex, individuals |
|---|---|---|---|---|---|
| `randi2023_wt` | Signal-propagation atlas, wild-type export (113 recordings: `gcamp`, `labels`, `stim_neurons`, `stim_volume_i`, `t`, `ds_name`) | OSF e2syt, file 9mecf `exported_data.tar.gz`, sha256 `d6e7b3d9…6ce836` | none stated on OSF; research use, not redistributed | Randi et al. 2023, *Nature* 623:406–414, https://doi.org/10.1038/s41586-023-06683-4 | Hermaphrodites ("Hermaphrodites were used in this study"); stage not stated (L2/L3 worms moved to dexamethasone plates and "grown until worms were ready for imaging"); 113 WT-background animals, one recording each. Inventory only — the models use Creamer's copy (below). |
| `randi2023_unc31` | Same atlas, *unc-31* background | OSF e2syt, file ty6sp `exported_data_unc31.tar.gz`, sha256 `8b99f661…af321a` | as above | as above | **Locked**: downloaded and checksummed, never extracted or read before unlock (`results/prereg/unlock.json`). Paper: 18 animals (deviation D3). |
| `creamer2025_data` | Creamer et al.'s copy of the Randi WT recordings (110 folders `pumpprobe_*`: raw traces, NaN masks, cleaned neuron labels, stimulation frames and neurons) | OSF qxhjd, file 2hdqk `2025_creamer_lds.zip`, sha256 `7a80fd4c…688f7d` | none stated on OSF; not redistributed | Creamer, Leifer & Pillow, bioRxiv https://doi.org/10.1101/2024.09.22.614271 (**unreviewed**) | As Randi WT; 110 of the 113 recordings (3 export recordings are absent: see `results/runs/*data_checks*/data_checks.md`). Training animals: 80 (split `hold_out_start = 0.9`); test animals are locked. |
| `creamer2025_code` | Creamer et al.'s code: LDS, EM, preprocessing; connectome files from NemaNode (`white_1986_jsh`, `white_1986_n2u`, `witvliet_2020_7`, `witvliet_2020_8`); released models | git commit `bba43302d50a4947804d98b01779856e648237cc` | MIT | as above | Connectomes: White et al. 1986 (https://doi.org/10.1098/rstb.1986.0056) and Witvliet et al. 2021 (https://doi.org/10.1038/s41586-021-03778-8); Randi et al. describe their own mask from the same four as "three adult connectomes … and an L4 connectome"; hermaphrodites. One individual per file. |
| `ripoll2023_figshare_couples` | 92 individual NPP–GPCR networks × short / mid / long range | figshare 24187119 v3 (version `08062023`), MD5 per file vs the figshare API, manifest `src/data/celegans/manifests/figshare_24187119_v3.json` | no licence field on figshare; not redistributed | Ripoll-Sánchez et al. 2023, *Neuron*, https://doi.org/10.1016/j.neuron.2023.09.043; collection https://doi.org/10.6084/m9.figshare.c.6895870.v1 | Built from CeNGEN (L4 hermaphrodites) + Beets 2023 couples (in vitro) + anatomy; not one individual. |
| `ripoll2023_figshare_aggregate` | Aggregate peptide networks (short / mid / long) | figshare 24187113 v2 (`08062023`) | as above | as above | as above |
| `ripoll2023_figshare_neurons` | Neuron information | figshare 24187104 v1 | as above | as above | — |
| `ripoll2023_repo` | Monoamine aggregate network (`08062023`), couple lists (92 peptide, 14 monoamine), CeNGEN threshold-4 per-neuron table used by the authors, anatomical table (range masks), MATLAB script, 2024 aggregate peptide networks (`01022024`, used only to explain the paper's densities) | GitHub `LidiaRipollSanchez/Neuropeptide-Connectome` @ `6689619236ba1b4681a9a77b3d918d513416336c`, sha256 per file | MIT | as above | Monoamine senders from Pereira et al. 2015 (below); receptors from CeNGEN (L4 hermaphrodites). |
| `pereira2015` | Neurotransmitter map of the hermaphrodite (Table 2, article XML) | eLife XML `elife-12432-v2.xml`, sha256 in `sources.py` | CC BY 4.0 | Pereira et al. 2015, *eLife* 4:e12432, https://doi.org/10.7554/eLife.12432 | Hermaphrodite; reporter analyses shown at L4 and adult (paper text). |
| `wang2024` | Neurotransmitter atlas: Supp. File 2 (hermaphrodite pathway genes, neurotransmitter per neuron), Supp. File 1 (scRNA comparison) | eLife supp1/supp2 v1, sha256 in `sources.py` | CC BY 4.0 | Wang et al. 2024, *eLife* 13:RP95402, https://doi.org/10.7554/elife.95402.3 | Hermaphrodite table used (male entries ignored); reporter alleles imaged in adults (figure titles, e.g. "adult hermaphrodite"). |
| `fenyves2020` | EleganSign sign predictions (NT+R): S1 Data (WormWiring), S5 Data (Cook 2019, Varshney 2011), S1 Table | PLoS supplementary files s003, s007, s011, sha256 in `sources.py` | CC BY 4.0 | Fenyves et al. 2020, *PLoS Comput Biol*, https://doi.org/10.1371/journal.pcbi.1007974 | Hermaphrodite connectomes; transmitter and receptor expression compiled from the literature (mixed stages). |
| `cengen2021` | CeNGEN threshold-4 ("stringent") table, neuron classes × genes | cengen.org `021821_stringent_threshold4.csv`, sha256 in `sources.py` | none stated; not redistributed | Taylor et al. 2021, *Cell*, https://doi.org/10.1016/j.cell.2021.06.023 | L4 hermaphrodites (as cited by Wang et al. 2024); pooled animals. Used for gene-id mapping and checks; the layers use the authors' per-neuron table in `ripoll2023_repo`. |
| `beets2023` | Peptide–GPCR map, author-manuscript supplement (Document S1 with Table S1; Data S1: trees, cDNA sequences) | Europe PMC `PMC7615250/supplementaryFiles` (zip rebuilt per request; its members are checked by sha256) | CC BY 4.0 (author manuscript) | Beets et al. 2023, *Cell Reports*, https://doi.org/10.1016/j.celrep.2023.113058 | In vitro receptor assays (no stage). **The full couple/EC50 table (journal supplement on `www.cell.com`) could not be downloaded (HTTP 403).** The preregistered couples are Ripoll-Sánchez's 92 couples (EC50 ≤ 500 nM, derived from Beets 2023). |
| `randi2023_paper` | Randi et al. 2023 full text (PMC XML) for published counts | NCBI E-utilities `PMC10632145`, sha256 in `sources.py` | CC BY 4.0 | as `randi2023_wt` | — |

## Known mismatches (details and numbers: `results/runs/<run_id>/data_checks.md`)

- **Stage.** Activity: hermaphrodites of unstated stage (most likely young
  adults, not verified). Wired mask: 3 adult + 1 L4 connectome. Peptide and
  monoamine receptors: CeNGEN L4. Transmitter identity: L4/adult reporters.
  Expression that starts after L4 or connections that change after L4 are
  therefore missed or misplaced; this is shared by real and shuffled layers, so
  it adds noise to both rather than favouring the real layer, but it can reduce
  the real layer's advantage (bias towards the null).
- **Individuals.** Every static layer is one or a few individuals (connectomes)
  or pooled animals (CeNGEN); activity is 110 different animals. Individual
  variability of wiring and expression is not modelled.
- **Sex.** Hermaphrodite everywhere (Wang et al.'s male entries are ignored).
- **Versions.** The preregistered peptide layer is version `08062023`; the
  densities quoted in Ripoll-Sánchez et al.'s text match the later `01022024`
  aggregates instead (both are downloaded; see the data-check report).
