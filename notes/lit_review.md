# Literature review — Phase 1 novelty check (2026-12-09)

Question checked: *has anyone built a whole-brain dynamical model of C. elegans that
combines chemical synapses, gap junctions, synaptic sign, neuropeptides and monoamines,
and validated it on functional data (signal propagation atlas and/or spontaneous
whole-brain activity)?*

## How the search was done

| Source | Status | How used |
|---|---|---|
| Google Scholar | **Blocked (HTTP 403 from scholar.google.com)** | Not searched. Coverage replaced by OpenAlex + web search. |
| OpenAlex API (indexes journals, bioRxiv, arXiv) | OK | 16 topic queries (2016+), forward citations of Bentley 2016, Ripoll-Sánchez 2023 (article + preprint), Randi 2023 (522 unique citing works, list in `notes/lit_search/forward_citations_2026-12-09.txt`), 2022+ publication lists of Leifer, Schafer, Flavell, Zimmer, Hobert, Beets, Samuel, Gleeson (OpenWorm). |
| PubMed (NCBI E-utilities) | OK | 6 Boolean queries. |
| arXiv API | OK | 7 queries. |
| bioRxiv | Search via OpenAlex; **direct page fetches return HTTP 403** | Preprint full texts read through PMC copies where available, otherwise abstract only. |
| Europe PMC API | Timed out | Not used. |
| Semantic Scholar API | HTTP 429 (rate limited) | Not used. |
| Web search (general) | OK | 11 queries, incl. lab-specific and "digital twin". |
| Publisher pages | nature.com redirects to login; APS, MDPI, Wiley, PNAS, OUP return 403 to scripts | Abstracts read via OpenAlex/PubMed; full text via PMC/arXiv where available. |

Scripts: `scripts/lit_search/*.py`. Every DOI below was resolved at doi.org on
2026-12-09 (all registered; log in `notes/lit_search/doi_resolution_2026-12-09.txt`).

**Access level** for each entry: **FT** = full text read (via PMC or arXiv; for long
papers part of the text was read through an automated summary, flagged where it
matters); **AB** = abstract only; **MD** = DOI resolved, metadata only (content
not yet read). Preprints are marked **[UNREVIEWED]**.

Limitations: no Google Scholar; OpenAlex may lag for preprints posted in the last
weeks; conference abstracts (Cosyne, CNS, worm meetings) and theses were not
systematically searched.

---

## A. Data sources (verified DOIs)

| Paper | Link | Access | Content relevant to us |
|---|---|---|---|
| Cook et al. 2019, *Nature* — whole-animal connectomes of both sexes | https://doi.org/10.1038/s41586-019-1352-7 | MD | Chemical + gap junction connectome. |
| Witvliet et al. 2021, *Nature* — connectomes across development | https://doi.org/10.1038/s41586-021-03778-8 | MD | 8 connectomes L1→adult (chemical synapses). |
| Taylor et al. 2021, *Cell* — CeNGEN, molecular topography of an entire nervous system | https://doi.org/10.1016/j.cell.2021.06.023 | MD | Single-neuron transcriptomes (receptors, peptides). |
| Wang et al. 2024, *eLife* — neurotransmitter atlas (Hobert lab) | https://doi.org/10.7554/elife.95402.3 | AB | 16 CRISPR knock-in reporters for Glu, ACh, GABA, 5-HT, DA, TA, OA in both sexes; new co-transmission and uptake sites. |
| Beets et al. 2023, *Cell Reports* — peptide–GPCR interaction map | https://doi.org/10.1016/j.celrep.2023.113058 | AB | 461 peptide–GPCR couples from 55,384 tested interactions. |
| Ripoll-Sánchez et al. 2023, *Neuron* — neuropeptidergic connectome | https://doi.org/10.1016/j.neuron.2023.09.043 (PMC7615469) | FT | See B2. |
| Bentley et al. 2016, *PLoS Comput Biol* — multilayer connectome | https://doi.org/10.1371/journal.pcbi.1005283 | AB | See B1. |
| Randi et al. 2023, *Nature* — signal propagation atlas | https://doi.org/10.1038/s41586-023-06683-4 (read as arXiv:2208.04790v3) | FT | See C1. |
| Atanas et al. 2023, *Cell* — brain-wide representations of behavior (WormWideWeb) | https://doi.org/10.1016/j.cell.2023.07.035 | AB | Brain-wide activity in freely moving worms with neuron identities (NeuroPAL). |
| Fenyves et al. 2020, *PLoS Comput Biol* — EleganSign synaptic polarity | https://doi.org/10.1371/journal.pcbi.1007974 (JATS XML from journals.plos.org, checked 2026-12-09) | FT | Sign source for H1. S1 Data = NT+R sign predictions per connection (WormWiring); S5 Data = alternative reconstructions (Varshney 2011, Cook 2019); labels excitatory / inhibitory / complex / unpredicted. See E1. |

**Data deposits checked 2026-12-09 (opened, not yet downloaded for analysis):**

- Ripoll-Sánchez 2023 figshare collection https://doi.org/10.6084/m9.figshare.c.6895870.v1
  (via api.figshare.com): aggregate short/mid/long networks (item 24187113,
  version `08062023`), individual NPP–GPCR networks (item 24187119: 92 couples ×
  3 ranges = 276 CSV files), neuron information (24187104). No licence field. No
  monoamine network in the collection.
- Ripoll-Sánchez code and data, https://github.com/LidiaRipollSanchez/Neuropeptide-Connectome
  (commit 6689619236ba1b4681a9a77b3d918d513416336c, MIT licence; Zenodo
  https://doi.org/10.5281/zenodo.8387059 cited in the paper): monoamine aggregate
  network `Adjacency matrices for networks/08062023_monoamine_connectome.csv`
  (302 × 302, entries 0–3 = number of monoamine–receptor couples), 14
  monoamine–receptor couples (`05062023_Ligand-receptor-interactions_Mon_from_Barry_Bentley.csv`),
  CeNGEN threshold-4 expression of peptides, GPCRs and monoamine receptors.
  The monoamine source-neuron table (Pereira et al. 2015) is referenced by the
  script but not in the repository. Paper (Methods, read via NCBI E-utilities
  full text): monoamine network built as in Bentley 2016, monoamine expression
  from the neurotransmitter atlas (ref. 83), receptor expression from CeNGEN.
- Creamer et al. code (commit bba43302d50a): connectome mask from four NemaNode
  files (`white_1986_jsh`, `white_1986_n2u`, `witvliet_2020_7`, `witvliet_2020_8`),
  OR-combined; chemical directed, electrical symmetric; mask = chem ∪ gap ∪
  diagonal; released models `models/connectome_constrained.pkl`,
  `fully_connected.pkl`, `shuffled_constrained.pkl`; config 200 EM steps.


---

## B. Static multilayer network studies (no dynamics)

**B1. Bentley, Branicky, …, Vértes, Schafer 2016.** *The Multilayer Connectome of
C. elegans.* PLoS Comput Biol. https://doi.org/10.1371/journal.pcbi.1005283 — AB.
Layers: chemical, gap junction, monoamine (putative, from expression), a subset of
neuropeptide links. Static. Not validated on activity. Result: monoamine layer is a
disassortative, star-like network with a rich club of broadcasting hubs; peptide
layer is recurrent and clustered; low overlap with the wired layers but significant
multilink motifs.

**B2. Ripoll-Sánchez, Watteyne, …, Beets, Vértes, Schafer 2023.** *The
neuropeptidergic connectome of C. elegans.* Neuron.
https://doi.org/10.1016/j.neuron.2023.09.043 — FT (PMC7615469; first ~40% verbatim,
rest via summary). Layers: neuropeptide (from Beets 2023 pairs: 92 peptide–receptor
gene couples at EC50 ≤ 500 nM; CeNGEN expression with stringent threshold),
monoamine (built following Bentley 2016), compared with synaptic and gap-junction
networks. Four diffusion-range models (short, mid, long, strata-constrained).
Static; no dynamical model; no comparison with measured activity found in the text
read. Numbers: short-range density 0.3437, mid-range 0.4429; 1,522 neuron pairs
have both synaptic and peptidergic links. Data are on figshare and in the OpenWorm
Connectome Toolbox.

**B3. Huang, Sun, Zhang, Deng, Peng 2017.** *Monoamine and neuropeptide connections
significantly alter the degree distributions of the C. elegans connectome.*
NeuroReport. https://doi.org/10.1097/wnr.0000000000000875 — AB. Layers: chemical,
gap, monoamine, neuropeptide. Static (degree distributions). No activity data.

**B4. Sharma, Renz, Hövel 2025.** *Discovering motifs to fingerprint multi-layer
networks: a case study on the connectome of C. elegans.* Eur Phys J B.
https://doi.org/10.1140/epjb/s10051-024-00848-4 — AB. Multilayer motif analysis vs
random networks of matched size and density. Static. No activity data.

**B5. Moutuou & Benali 2025.** *Brain functions emerge as thermal equilibrium states
of the connectome.* Phys Rev Research. https://doi.org/10.1103/jmqh-bqnc — AB.
Anatomical + extrasynaptic connectomes; KMS equilibrium states define a
"functional connectome". Static (analytic). The abstract reports no comparison
with measured activity.

**B6. Sunil, Benali, Moutuou 2026 [UNREVIEWED].** *Thermodynamic connectivity reveals
functional specialization and multiplex organization of extrasynaptic signaling.*
arXiv. https://doi.org/10.48550/arxiv.2604.02057 — FT (second half via summary).
Synaptic connectome (302 neurons, 16,857 directed synapses) + neuropeptide layer
(54,035 directed edges). Static (closed-form resolvent, one parameter chosen by
maximum entropy, not fitted to data). Monoamines left to future work. No validation
on measured activity (Randi 2023 only cited). Result: four communication regimes
(synaptic-only sensorimotor, extrasynaptic-only homeostatic, etc.).

**B7. Reyner-Fuentes, Rudolph, Peláez-Moreno, Valverde-Albacete 2026 [UNREVIEWED].**
*Every route counts, but some count more: a max-plus view of the C. elegans brain.*
arXiv. https://doi.org/10.48550/arxiv.2610.37587 — AB. Proposes a functional
connectome from the time-varying combination of electrical, synaptic, monoaminergic,
neuropeptidergic and hormonal layers, analysed with max-plus algebra (dominant
feedback loops). Static analysis; the abstract reports no validation on activity.

**B8. Vickneswaran, Ponzi, Sinha, Cohen, Larson, Gleeson 2026 [UNREVIEWED]
(OpenWorm).** *The C. elegans Connectome Toolbox.* bioRxiv.
https://doi.org/10.64898/2026.11.04.764366 — AB + website
(https://openworm.org/ConnectomeToolbox/, read). Resource integrating White 1986,
Varshney 2011, Bentley 2016 (monoamine, peptide), Cook 2019/2020, Witvliet 2021,
Randi 2023 (functional), Ripoll-Sánchez 2023 (short/mid/long), Yim 2024, Wang 2024
(neurotransmitters). No dynamical model using extrasynaptic layers is described on
the index page. Useful as a cross-check for our loaders.

**B9. Dvali, Seguin, Betzel, Leifer 2025.** *Diverging network architecture of the
C. elegans connectome and signaling network.* PRX Life.
https://doi.org/10.1103/6wgv-b9m6 — AB. Compares the modular structure of the
measured signal-propagation network with the anatomical connectome: signaling
modules do not align with anatomical modules, and the signaling rich club differs
(only AVEL/R shared). Static. Validated by definition on Randi 2023 data.

---

## C. Predicting the signal propagation atlas or spontaneous activity from anatomy

**C1. Randi, Sharma, Dvali, Leifer 2023.** *Neural signal propagation atlas of
C. elegans.* Nature. https://doi.org/10.1038/s41586-023-06683-4 — FT (arXiv v3;
Methods via summary). 23,433 neuron pairs measured by optogenetic stimulation +
whole-brain calcium imaging, wild type and *unc-31* (dense-core-vesicle release
defective). Anatomical model: dynamical, parameter-free biophysical model with
chemical synapses + gap junctions (average of 3 adult connectomes from White 1986
and Witvliet 2021, plus one L4), signs "estimated from gene expression" for
Glu/ACh/GABA (ambiguous → excitatory). Result: pairwise agreement with the atlas
was poor (R² < 0 for wild-type pairs); fitting weights and signs on the connectome
improved agreement but "overall agreement remained poor"; *unc-31* animals agree
better with anatomy. 53 pairs were functionally connected in WT but not in *unc-31*
(conservative lower bound); peptide–GPCR pairs (Beets 2023, Ripoll-Sánchez 2023)
were used only to **annotate** these pairs, not inside a model. Monoamines: not
analysed. The measured atlas predicted spontaneous-activity correlations (immobilized
worms) better than anatomy-based models (values in Fig. 6 only).

**C2. Creamer, Leifer, Pillow 2024/2025 [UNREVIEWED].** *Bridging the gap between the
connectome and whole-brain activity in C. elegans.* bioRxiv.
https://doi.org/10.1101/2024.09.22.614271 — FT (PMC12485687, v3, 2025-09-26).
Model: latent linear dynamical system (Kalman/EM) whose weight matrix is non-zero
only between neurons sharing a chemical or electrical synapse (sum of White 1986 +
Witvliet 2021 adult and L4 connectomes); signs and magnitudes are **learned** from
data; no neuropeptide or monoamine layer. Data: Randi 2023 perturbation recordings
(110 animals; trained on 80, tested on 30 held-out animals). Results: correlation
with held-out stimulus-response amplitudes 0.15 vs train–test reproducibility 0.16
(relative 0.92); shuffled-connectome models perform much worse; a fully connected
model is **not better overall**, but is better on 56 purely extrasynaptic pairs
(p = 0.011); held-out neuron reconstruction mean r = 0.30. No spontaneous-activity
dataset; no free-parameter count given. **This is the closest prior work and sets
the baseline we must beat.**

**C3. Sale & Richardson 2026 [UNREVIEWED].** *Connectome structure constrains neural
activity across scales.* bioRxiv. https://doi.org/10.64898/2026.11.03.762695 — AB.
Parameter-free path-based predictor of whether stimulating one neuron evokes a
response (Randi data) beats direct connectivity; most information is in two-step
paths; coarse-graining to cell classes preserves prediction. Static, wired only.

**C4. Uzel, Kato, Zimmer 2022.** *A set of hub neurons and non-local connectivity
features support global brain dynamics in C. elegans.* Curr Biol.
https://doi.org/10.1016/j.cub.2022.06.039 — AB. Graph features of the wired
connectome (triplet motifs, input similarity; hub neurons) predict correlations in
whole-brain activity; inhibiting hubs disrupts brain-wide correlations. Static
predictor validated on whole-brain imaging. Chemical/gap split not checked.

**C5. Dag, Nwabudike, …, Towlson, Flavell 2023.** *Dissecting the functional
organization of the C. elegans serotonergic system at whole-brain scale.* Cell.
https://doi.org/10.1016/j.cell.2023.04.023 — AB. Maps all serotonin-receptor
expression sites onto the connectome; receptor expression **together with synaptic
connectivity helps predict which neurons show serotonin-associated activity** in
whole-brain imaging. One monoamine, statistical (not dynamical) model, validated on
functional data. Also provides whole-brain data with serotonin manipulations.

---

## D. Whole-brain / "digital twin" simulations (2022 onward)

**D1. Zhao, Wang, …, Du, Ma, Huang 2024 (BAAIWorm).** *An integrative data-driven
model simulating C. elegans brain, body and environment interactions.* Nat Comput
Sci. https://doi.org/10.1038/s43588-024-00738-w — FT (PMC11659166, partly via
summary). 136 multicompartment neurons, chemical synapses + gap junctions (Cook
2019 counts), synaptic polarity and weights **optimized by gradient descent** to
match the correlation matrix of 65 neurons from whole-brain imaging (Uzel 2022
data); no neuropeptides, no monoamines. Coupled to a 3D body/environment. Result:
simulated vs experimental correlation matrix MSE 0.076; reproduces zigzag
chemotaxis. No held-out evaluation reported.

**D2. Morrison & Young 2025.** *A data-driven biology-based network model reproduces
C. elegans premotor neural dynamics.* PLoS Comput Biol.
https://doi.org/10.1371/journal.pcbi.1013818 — FT (partly). Core of 15 premotor
neurons driven by ~137 connectome inputs; gap junctions (White connectome) +
chemical synapses whose signs/weights are fitted by regression to Atanas 2023
whole-brain data (22 datasets); no peptide/monoamine layer; no separate held-out
test reported. Reproduces forward/reversal switching statistics; gap junctions
drive synchrony, synapses drive switching.

**D3. Moza & Zhang 2025 [UNREVIEWED] (CeDNe).** *A multi-scale computational framework
for modeling structure–function relationships in the C. elegans nervous system.*
bioRxiv. https://doi.org/10.1101/2025.11.03.683805 — FT (PMC12637529, partly).
Graph framework holding chemical, gap, neuropeptide (Ripoll-Sánchez) and
activity-derived edges; putative transmitter per synapse from ligand + receptor
expression (3,709 synapses annotated). The rate-model simulation shown is a 7-node
toy circuit with random weights; no fit to measured activity.

**D4. Lee 2026 [UNREVIEWED].** *What an atlas-fitted connectome can and cannot do.*
bioRxiv. https://doi.org/10.64898/2026.09.06.749731 — AB. OpenWorm c302 302-neuron
network with dynamics fitted once to the signal propagation atlas, plus body model;
signed chemical synapses and gap junctions (no peptide/monoamine layer mentioned).
Behavioural study (chemotaxis by stimulating interneurons); shuffling wiring cut
performance to a fifth, carried by the gap-junction layer. Full text still not
obtained (2026-12-09): www.biorxiv.org returns a Cloudflare challenge (HTTP 403)
to scripted requests, including the JATS XML listed by the bioRxiv API (v1
2026-09-09, v2 2026-09-10, CC BY-NC, not yet published in a journal).

**D5. Sar, Patton, Towlson, Davidsen 2026.** *Synchronization properties in
C. elegans.* PLoS Comput Biol. https://doi.org/10.1371/journal.pcbi.1014152 — AB.
Dynamical model on the structural connectome; in-silico stimulation defines
functional communities, which are gap-junction-assortative. The abstract reports
no fit to measured activity; no extrasynaptic layers.

**D6. Maertens, Schöll, Ruiz, Hövel 2020.** *Multilayer network analysis of
C. elegans: looking into the locomotory circuitry.* Neurocomputing.
https://doi.org/10.1016/j.neucom.2020.11.015 — FT (arXiv:2006.08771 HTML, partly).
Seven-layer network (ACh, Glu, GABA, monoamine, peptide, electrical, neuromuscular;
transmitter data partly from ref. [5], likely Bentley 2016). Hindmarsh–Rose
dynamics on the locomotory subnetwork use **only** Glu/ACh/GABA (sign via reversal
potential) + gap junctions; peptide and monoamine links are **excluded from the
dynamics**. Compared with behaviour and qualitatively with a few neurons; no
whole-brain data.

**D7. Ortega de Farias & Valverde Albacete 2025.** *Dynamic modeling of C. elegans
locomotion: integrating synaptic, electrical, and peptidergic pathways.*
https://doi.org/10.60096/fundacionavanza/4002025 — FT (PDF from
https://daciu.com/user/articulos/2025/articulo-400-2025-2.pdf, read 2026-12-09).
**Student research report** from the DACIU programme (Fundación Avanza;
Universidad Rey Juan Carlos), dated 2025-05-01; **not peer-reviewed**. Builds a
"Neural Signal Matrix" (> 90 neuron classes) in Gephi from Varshney 2011 (chemical
+ gap), Randi 2023 (direction/strength) and Ripoll-Sánchez 2023 (peptides); signs
from the Randi atlas, else from literature polarity maps; no monoamine layer.
Rate-type equations simulated in Julia with a simple body. Only qualitative
result ("preliminary simulations recreated alternating AVB–VB–DB cycles");
calcium-imaging validation and DCV-mutant perturbations are listed as **future
work**. Not a competing result.

**D8. Chen, Yu, Xue 2023.** *A connectome-based digital twin C. elegans capable of
intelligent sensorimotor behavior.* Mathematics. https://doi.org/10.3390/math11112442
— AB. Connectome-based network + body trained on behaviour (chemotaxis). Wired
only; no neural-activity validation.

**D9. Sacristán, …, Hövel, …, Ochs 2024 [UNREVIEWED].** *Bio-inspired augmented
reality: an interactive digital twin of C. elegans.* bioRxiv.
https://doi.org/10.1101/2024.05.29.596399 — AB. Circuit-level emulation (279 of 282
somatic neurons per search snippet) + locomotion; visualization focus; no
activity validation reported in abstract.

**D10. Toyoshima, …, Iino 2024.** *Ensemble dynamics and information flow deduction
from whole-brain imaging data.* PLoS Comput Biol.
https://doi.org/10.1371/journal.pcbi.1011848 — AB. Data-driven stochastic
whole-brain model from imaging; infers gap-junction importance. Layer content not
stated in abstract.

**D11. Data-driven / ANN models without connectome layers:** Simeon et al. 2024,
IEEE SoutheastCon, https://doi.org/10.1109/southeastcon52093.2024.10500049 (AB;
next-step prediction scaling); Simeon et al. 2024 [UNREVIEWED] arXiv,
https://doi.org/10.48550/arxiv.2411.12091 (AB; homogenized 12 activity datasets +
connectomes, useful resource); Nuzzi, Mattia, Pezzulo 2026 [UNREVIEWED] bioRxiv,
https://doi.org/10.64898/2026.06.05.730482 (AB; latent generative "digital twin",
no connectome). Perspective: Haspel et al. 2023 [UNREVIEWED] arXiv,
https://doi.org/10.48550/arxiv.2308.06578 (AB; argues for whole-system
input–output identification in C. elegans).

---

## E. Synaptic sign from expression

**E1. Fenyves, Szilágyi, Vassy, Sőti, Csermely 2020.** *Synaptic polarity and
sign-balance prediction using gene expression data in the C. elegans chemical
synapse neuronal connectome network.* PLoS Comput Biol.
https://doi.org/10.1371/journal.pcbi.1007974 — AB. Presynaptic Glu/ACh/GABA +
postsynaptic ionotropic receptor expression; predicts sign for > 2/3 of 3,638
connections (20,589 synapses); E:I ≈ 4:1. Static. Tool: EleganSign.

**E2. Harris, Wytock, Kovács 2022.** *Computational inference of synaptic polarities
in neuronal networks.* Adv Sci. https://doi.org/10.1002/advs.202104906 — AB.
Wiring-rule model from NT and receptor expression resolves 356 polarities beyond
1,752 known; supervised spatial model reaches > 95% precision. Static.

**E3. Szilágyi, Gulyás, Vassy, Csermely, Fenyves 2026.** *Signed motif analysis of
the C. elegans neuronal network.* BMC Biol.
https://doi.org/10.1186/s12915-026-02641-4 — AB. Uses expression-derived signs;
over-represented positive feed-forward and negative feedback loops. Static.

**E4. Used inside dynamical models:** Randi 2023 (C1) signs from gene expression,
ambiguous → excitatory; CeDNe (D3) putative transmitter per synapse; Creamer (C2),
BAAIWorm (D1), Morrison & Young (D2) instead **learn** signs from activity. No
study found that compares expression-derived vs learned signs on held-out
functional data.

---

## F. Lab-by-lab check (2022 onward, OpenAlex author records + web search)

- **Leifer** (Princeton): Randi 2023 (C1); Creamer 2024 (C2); Dvali 2025 (B9);
  TWISP tool (Sharma et al. 2024, Genetics, https://doi.org/10.1093/genetics/iyae077,
  MD); atlas data on OSF incl. WT and *unc-31*. No model with peptide/monoamine
  layers found.
- **Schafer / Vértes** (LMB / KU Leuven): Ripoll-Sánchez 2023 (B2); reviews of
  wired + wireless connectome (2024, 2025); entropic multifunctionality measure
  (2026); DeorphaNN peptide–GPCR prediction (2026); cross-species peptide
  connectomes. All static/structural.
- **Beets** (KU Leuven): Beets 2023 (A); reviews 2024–2026; circuit-level peptide
  studies. No whole-brain model.
- **Hobert** (Columbia): Wang 2024 NT atlas (A); monoamine neurons in *Pristionchus*
  (2025/26); comparative connectomics (2025). No dynamical model.
- **Flavell** (MIT): Atanas 2023 (A); Dag 2023 (C5); Pradhan 2025 (Nat Commun,
  https://doi.org/10.1038/s41467-025-58478-y, AB: neuropeptides in sickness
  behaviour with brain-wide imaging); Kramer 2026 (Nat Neurosci,
  https://doi.org/10.1038/s41593-026-02257-5, AB: tyramine coordinates neural
  sequences). Functional data with neuromodulator perturbations; no multilayer
  dynamical model.
- **Zimmer** (Vienna): Uzel 2022 (C4); Avila et al. 2025 PNAS fibration symmetries
  from connectome + activity (https://doi.org/10.1073/pnas.2417850122, AB);
  Madhusudhanan et al. 2026 [UNREVIEWED] (https://doi.org/10.64898/2026.09.03.749061,
  AB: neuromodulatory contributions to decision states). No multilayer model.
- **Samuel** (Harvard): whole-brain imaging during mating (2021), olfaction (2023,
  2026 [UNREVIEWED]); extrasynaptic signaling in juvenile motor circuit (2022). No
  whole-brain multilayer model found.
- **OpenWorm** (Gleeson, Larson): c302 (2018); Connectome Toolbox 2026 (B8);
  design document DD006 (see F2).


### F2. Follow-ups (2026-12-09)

**OpenWorm DD006, "Neuropeptidergic Connectome Integration".** Read from
github.com/openworm/openworm_docs, branch `integrate-design-documents` (commit
4dc7ba4d, file `docs/design_documents/DD006_Neuropeptidergic_Connectome_Integration.md`).
Status **"Proposed (Phase 4)"**, dated 2026-02-14, authored "OpenWorm Core Team".
Plans to add Ripoll-Sánchez peptide–receptor interactions to c302 as a slow
conductance-modulation layer. Its primary validation is close to our H3: the
peptides-ON minus peptides-OFF simulation difference should correlate with the
measured Randi WT − *unc-31* difference (target r > 0.3), plus ≥ 3 peptide
knockout phenotypes. Differences from our plan: biophysical c302 model, peptides
only (monoamines explicitly out of scope), no shuffled-layer nulls, no held-out
animals, no sign layer. No implementation found: no `dd006`/peptide branch in
github.com/openworm/c302 (`git ls-remote`, 2026-12-09). **Risk:** an open project
has publicly planned a similar *unc-31* test; our distinguishing features are the
matched-null design, held-out evaluation, like-for-like comparison with Creamer's
model, and monoamine/peptide separation. (DD006 cites the Ripoll-Sánchez DOI
inconsistently, once as 10.1016/j.neuron.2023.07.002; the correct DOI is
10.1016/j.neuron.2023.09.043.)

**Creamer et al. code and data.** github.com/Nondairy-Creamer/Creamer_LDS_2024
(README refers to it as Creamer_LDS_2026), MIT licence, cloned at commit
bba43302d50a (2026-05-11). Contains the EM/Kalman LDS code, the four connectomes
used for the mask (White 1986 JSH, N2U; Witvliet 2020 datasets 7, 8, from
NemaNode, 2025-11-01), configuration files, and **released trained models**
(`connectome_constrained.pkl`, `fully_connected.pkl`, `shuffled_constrained.pkl`),
measured STAMs and correlations. Split: 80 training / 30 held-out recordings,
chosen deterministically from sorted recording names (`hold_out_start=0.9`). The
*unc-31* preprocessing branch exists but is commented out (they used WT only). The
repository also holds a peptide adjacency (`peptide.pkl`) and Leifer
extrasynaptic pairs used for figures. README: ~40 h per fit on a desktop, ~10 h on
10 CPUs.

**Randi et al. data (OSF).** Project e2syt ("Neural signal propagation atlas of
C. elegans", public; files listed via the OSF API 2026-12-09):
`exported_data.tar.gz` (WT, plain text, 523 MB), `exported_data_unc31.tar.gz`
(*unc-31*, 85 MB), `exported_data_full.tar.gz` (1.1 GB, for the Leifer Python
libraries), pre-review versions, `spont_data_fig6.zip` (spontaneous activity,
2.4 MB) and a `raw_extracted_data` folder. Creamer's preprocessed data: OSF project
qxhjd, `2025_creamer_lds.zip` (162 MB). SHA-256 checksums recorded in
`notes/preregistration.md`. No licence is set on either OSF project (to clarify
before redistribution; downloading for research use is fine).

**Metadata check of core papers.** Crossref title, first and last author, year and
venue for Bentley 2016, Ripoll-Sánchez 2023, Randi 2023, Creamer 2024, Beets 2023,
Wang 2024, Taylor 2021, Cook 2019, Witvliet 2021, Atanas 2023, Fenyves 2020 and
Dvali 2025 all match the entries above
(`notes/lit_search/crossref_check_2026-12-09.tsv`). Last authors per Crossref:
Beets 2023 → Schoofs; Taylor 2021 → Miller; Cook 2019 → Emmons.

---

## G. Layer coverage table

Legend: **D** = layer used in a dynamical model; **S** = in a static network/analysis
only; **L** = sign learned/fitted from activity (not from expression); **A** =
post-hoc annotation only; **–** = not used; **?** = unclear from what was read.
Bottom rows: whether the work has a dynamical model and whether it is validated on
measured neural activity (atlas = Randi 2023; WB = whole-brain imaging).

| Layer | Bentley 2016 | Maertens 2020 | Uzel 2022 | Randi 2023 | Ripoll-S. 2023 | Dag 2023 | BAAIWorm 2024 | Creamer 2024 | Morrison 2025 | Ortega 2025 (report) | CeDNe 2025 | Moutuou 2025 | Lee 2026 | Sar 2026 | Sunil 2026 | Reyner 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Chemical synapses | S | D | S | D | S | S | D | D | D | D | S | S | D | D | S | S |
| Gap junctions | S | D | ? | D | S | ? | D | D | D | D | S | ? | D | D | ? | S |
| Synaptic sign | – | D (by NT) | – | D (expr.) | – | – | L | L | L | atlas/lit. | S (expr.) | ? | D (source ?) | ? | – | ? |
| Neuropeptide | S (subset) | S | – | A | S | – | – | – | – | D | S | S | – | – | S | S |
| Monoamine | S | S | – | – | S | S (5-HT only) | – | – | – | – | – | ? | – | – | – | S |
| Dynamical model? | no | yes (locomotor subnet) | no | yes (param-free) | no | no | yes (136 n.) | yes (LDS) | yes (premotor) | yes | toy only | no | yes (302 n.) | yes | no | no |
| Validated on activity? | no | qualitative | WB | atlas + spont. | no | WB | WB (fit, no held-out) | atlas (held-out) | WB (fit) | no (qualitative) | no | no | atlas (fit) | no | no | no |

---

## H. Conclusion of the novelty check

No study was found that combines all five layers in one dynamical model and
validates it on functional data. The closest pieces are: (i) Creamer et al.
(connectome-constrained LDS, chemical + gap only, learned signs, held-out atlas
data, shuffled-connectome control); (ii) Randi et al. (parameter-free chemical +
gap + expression-signed model; peptides only as annotation); (iii) Maertens et al.
and Ortega de Farias et al. (multilayer networks, but peptide/monoamine links either
excluded from the dynamics or validated only on locomotion); (iv) Dag et al.
(one monoamine layer, statistical prediction of whole-brain activity); (v) static
multilayer analyses (Bentley, Ripoll-Sánchez, Moutuou, Sunil, Reyner-Fuentes).

Important constraint from Creamer et al.: on the wild-type atlas the wired-only
model already reaches 92% of the data's own reproducibility, and adding arbitrary
extra connections did not help overall (only on 56 extrasynaptic pairs). Any gain
from peptide/monoamine layers on the WT atlas is therefore expected to be small and
concentrated in specific pairs; *unc-31* data, spontaneous/slow-timescale activity
and neuromodulator-perturbation datasets are where those layers can show an effect.

Follow-ups done 2026-12-09: Ortega de Farias 2025 read (student report, no
quantitative validation); OpenWorm DD006 read (proposed, not implemented; similar
*unc-31* test planned); Creamer code and data located. Still open: Lee 2026 full
text (bioRxiv blocks scripted access); Google Scholar check from a network where it
is reachable.
