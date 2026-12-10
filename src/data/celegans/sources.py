"""Registry of C. elegans raw data sources (verified 2026-12-09).

Every URL here was opened and checked (see notes/lit_review.md and
data/README.md). ``scripts/download_data.py`` downloads each source into
``DATA_DIR/celegans/<key>/`` and verifies it:

- ``http`` files: SHA-256 in this file (for OSF files it equals the SHA-256
  that the OSF API reports);
- ``git`` sources: the exact commit (content-addressed);
- ``github_files``: single files at an exact commit, SHA-256 in this file;
- ``figshare`` items: a fixed item version; per-file SHA-256 in
  ``manifests/figshare_<id>_v<version>.json`` (written after the first download,
  whose MD5s were checked against the figshare API).

``locked=True`` (the *unc-31* archive): downloaded and checksummed only. It is
never extracted, listed or read until ``results/prereg/unlock.json`` exists
(preregistration Section 1).

Third-party data are never redistributed (CLAUDE.md): only this registry and
the checksums are committed.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RemoteFile:
    url: str
    path: str  # relative to DATA_DIR/celegans/<key>/
    sha256: str | None = None  # None only before the first verified download
    dynamic: bool = False  # server rebuilds the file per request: verify `members` instead


@dataclass(frozen=True)
class Source:
    key: str  # short identifier, also the folder name under data/celegans/
    description: str
    citation: str  # short citation; DOI in notes/lit_review.md and data/README.md
    kind: str  # "http" | "git" | "github_files" | "figshare"
    files: tuple[RemoteFile, ...] = ()
    repo: str | None = None  # git / github_files
    commit: str | None = None  # git / github_files
    figshare_id: int | None = None
    figshare_version: int | None = None
    extract: tuple[str, ...] = ()  # archives (paths) to unpack after verification
    members: tuple[tuple[str, str], ...] = ()  # (path under extracted/, sha256) checked after unpacking
    locked: bool = False  # test data: download + checksum only
    license: str = "unknown"
    groups: tuple[str, ...] = field(default=("all",))


OSF = "https://osf.io/download/{}/"
RIPOLL_REPO = "https://github.com/LidiaRipollSanchez/Neuropeptide-Connectome"
RIPOLL_COMMIT = "6689619236ba1b4681a9a77b3d918d513416336c"
RIPOLL_RAW = f"https://raw.githubusercontent.com/LidiaRipollSanchez/Neuropeptide-Connectome/{RIPOLL_COMMIT}/"
PLOS_SUPP = "https://journals.plos.org/ploscompbiol/article/file?type=supplementary&id=10.1371/journal.pcbi.1007974.{}"

RIPOLL_FILES = [
    "LICENSE",
    "Adjacency matrices for networks/08062023_monoamine_connectome.csv",
    "Scripts & data/05062023_Ligand-receptor-interactions_Mon_from_Barry_Bentley.csv",
    "Scripts & data/20230602_Ligand_receptors_interactions_all_EC50_explicit_500nM.csv",
    "Scripts & data/072022_anatomical_class.csv",
    "Scripts & data/26012022_num_neuronID.txt",
    "Scripts & data/30072020_CENGEN_threshold4_expression_NPP_NPR_MR_LGC_allneurons.csv",
    "Scripts & data/Run_all_analysis_from_paper.m",
    # later aggregate version (2024); used only to explain the densities quoted in the paper
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_short_range_model.csv",
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_mid_range_model.csv",
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_long_range_model.csv",
]
RIPOLL_SHA256: dict[str, str] = {
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_short_range_model.csv":
        "ee630f66dbb78a49d1818bd5209f1f9a0ee46400c061126e30d0d0a4b9d2e44d",
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_mid_range_model.csv":
        "97569885d58d947c2526e6ecc26c8b191b074d1b065f4da224102298203ad141",
    "Adjacency matrices for networks/01022024_neuropeptide_connectome_long_range_model.csv":
        "57ebc0919860bafcb866e63f5ae06b8b5d59427897d8bd230b4461bfa833f6fe",
    "LICENSE":
        "b7c0c4a1c0553dd9da3e4d7d6571b3c70bc2dbc5c66b69bf8bbd3d262c101229",
    "Adjacency matrices for networks/08062023_monoamine_connectome.csv":
        "629c99a54190940be954b5281fb414553dcb2e4913ced34f355aab27b3c9650f",
    "Scripts & data/05062023_Ligand-receptor-interactions_Mon_from_Barry_Bentley.csv":
        "e539871840e9455b28f1a49444d1a916f8e5ff0178e88ba35d4f82dc9360678a",
    "Scripts & data/20230602_Ligand_receptors_interactions_all_EC50_explicit_500nM.csv":
        "18658858eae87734b45a1c912bef4acc389a61cb5be7fce18bac96edcdb3e6ec",
    "Scripts & data/072022_anatomical_class.csv":
        "affa2e5de66bd53810f4dfd238e3ac811c84dc246dbe74fba3729c17382da7b5",
    "Scripts & data/26012022_num_neuronID.txt":
        "0f3a73e4f3cda8c9693c75f3c8df18c5b51dd64da6b05a840df7fb18827f954b",
    "Scripts & data/30072020_CENGEN_threshold4_expression_NPP_NPR_MR_LGC_allneurons.csv":
        "b3055e3e954273a9f15e9ad288f3d7e0f14f6a5ad7c2580861cf7a7750f4f3e5",
    "Scripts & data/Run_all_analysis_from_paper.m":
        "f58de8ef2339824ad80e61780a7a371c0c50d1d25f7e7835e8209e2a9a95af3a",
}

SOURCES: list[Source] = [
    Source(
        "randi2023_wt",
        "Signal propagation atlas, wild type, exported traces (Randi et al. 2023, OSF e2syt)",
        "Randi et al. 2023, Nature",
        "http",
        files=(RemoteFile(OSF.format("9mecf"), "exported_data.tar.gz",
                          "d6e7b3d93175b40b7ae17bde2182835e9c2144388142c522ee9be3832f6ce836"),),
        extract=("exported_data.tar.gz",),
        license="none stated on OSF (research use; not redistributed)",
    ),
    Source(
        "randi2023_unc31",
        "Signal propagation atlas, unc-31 mutants (Randi et al. 2023, OSF e2syt) - LOCKED test data",
        "Randi et al. 2023, Nature",
        "http",
        files=(RemoteFile(OSF.format("ty6sp"), "exported_data_unc31.tar.gz",
                          "8b99f6610dbb2d6ab0b8dd6ad15646fe1c120da25dd9bb725f36f530b2af321a"),),
        locked=True,
        license="none stated on OSF (research use; not redistributed)",
    ),
    Source(
        "creamer2025_data",
        "Creamer et al. preprocessed Randi atlas recordings (OSF qxhjd)",
        "Creamer, Leifer & Pillow, bioRxiv 2024.09.22.614271 (unreviewed)",
        "http",
        files=(RemoteFile(OSF.format("2hdqk"), "2025_creamer_lds.zip",
                          "7a80fd4c241ba0023dfba17960dbe8d8411dfc6379d0b3cbac227b343e688f7d"),),
        extract=("2025_creamer_lds.zip",),
        license="none stated on OSF (research use; not redistributed)",
    ),
    Source(
        "creamer2025_code",
        "Creamer et al. LDS code, NemaNode connectome files and released models",
        "Creamer, Leifer & Pillow, bioRxiv 2024.09.22.614271 (unreviewed)",
        "git",
        repo="https://github.com/Nondairy-Creamer/Creamer_LDS_2024",
        commit="bba43302d50a4947804d98b01779856e648237cc",
        license="MIT",
    ),
    Source(
        "ripoll2023_figshare_aggregate",
        "Neuropeptide connectome aggregate networks, short/mid/long range (figshare 24187113)",
        "Ripoll-Sanchez et al. 2023, Neuron",
        "figshare", figshare_id=24187113, figshare_version=2,
        license="none stated on figshare (not redistributed)",
    ),
    Source(
        "ripoll2023_figshare_couples",
        "Individual NPP-GPCR networks, 92 couples x 3 ranges (figshare 24187119)",
        "Ripoll-Sanchez et al. 2023, Neuron",
        "figshare", figshare_id=24187119, figshare_version=3,
        license="none stated on figshare (not redistributed)",
    ),
    Source(
        "ripoll2023_figshare_neurons",
        "Neuron information table (figshare 24187104)",
        "Ripoll-Sanchez et al. 2023, Neuron",
        "figshare", figshare_id=24187104, figshare_version=1,
        license="none stated on figshare (not redistributed)",
    ),
    Source(
        "ripoll2023_repo",
        "Ripoll-Sanchez code repository files: monoamine network, couple lists, anatomy, CeNGEN thr. 4",
        "Ripoll-Sanchez et al. 2023, Neuron",
        "github_files",
        repo=RIPOLL_REPO, commit=RIPOLL_COMMIT,
        files=tuple(RemoteFile(RIPOLL_RAW + p.replace(" ", "%20").replace("&", "%26"), p, RIPOLL_SHA256[p])
                    for p in RIPOLL_FILES),
        license="MIT",
    ),
    Source(
        "fenyves2020",
        "EleganSign synaptic polarity predictions: S1 Data (NT+R, WormWiring), S5 Data (alternative reconstructions), S1 Table",
        "Fenyves et al. 2020, PLoS Comput Biol",
        "http",
        files=(
            RemoteFile(PLOS_SUPP.format("s003"), "S1_Data.xlsx",
                       "85959066fd7cbdbc2024d0ebb323b71c4365f4083bc85e555ee973f470697c47"),
            RemoteFile(PLOS_SUPP.format("s007"), "S5_Data.xlsx",
                       "35902e0f43842ed25a65b4cc1c95028bcd73db121c6ad4d831ddc5ce5612ec81"),
            RemoteFile(PLOS_SUPP.format("s011"), "S1_Table.xlsx",
                       "a8d6e77b464f89c58d21a386a5c0eaf3d2dd15428820759224c79c54b1431b40"),
        ),
        license="CC-BY-4.0",
    ),
    Source(
        "wang2024",
        "Neurotransmitter atlas: hermaphrodite pathway-gene expression (supp2) and scRNA table (supp1)",
        "Wang et al. 2024, eLife 13:RP95402",
        "http",
        files=(
            RemoteFile("https://cdn.elifesciences.org/articles/95402/elife-95402-supp1-v1.xlsx", "elife-95402-supp1-v1.xlsx",
                       "bc472336595b6dc631bf52c265e5a347dfb9f57cbe665edd5f2e45e5156c9d66"),
            RemoteFile("https://cdn.elifesciences.org/articles/95402/elife-95402-supp2-v1.xlsx", "elife-95402-supp2-v1.xlsx",
                       "ad5175b5e53748acf77c6dfff1b5efcf15ed4364091239bd2def0095544eb18c"),
        ),
        license="CC-BY-4.0",
    ),
    Source(
        "pereira2015",
        "Neurotransmitter map of the hermaphrodite (Table 2, article XML)",
        "Pereira et al. 2015, eLife 4:e12432",
        "http",
        files=(RemoteFile("https://cdn.elifesciences.org/articles/12432/elife-12432-v2.xml", "elife-12432-v2.xml",
                          "e40a058d588fde8462455f4a795d44aa77d7a1ec235a6a8ccdc3e86bb1b2f15e"),),
        license="CC-BY-4.0",
    ),
    Source(
        "cengen2021",
        "CeNGEN L4 neuron expression, stringent threshold 4 (021821)",
        "Taylor et al. 2021, Cell",
        "http",
        files=(RemoteFile("https://cengen.org/storage/021821_stringent_threshold4.csv", "021821_stringent_threshold4.csv",
                          "478791be7f43d46e11cb751cf12016ae517d59b34db3325f29703646853df875"),),
        license="none stated (research use; not redistributed)",
    ),
    Source(
        "beets2023",
        "Peptide-GPCR interaction map: author-manuscript supplement (Table S1 PDF, Data S1). The full EC50 table (journal supplement on www.cell.com) is blocked from here (HTTP 403); the preregistered couples come from ripoll2023_repo (92 couples, EC50 <= 500 nM, derived from Beets 2023)",
        "Beets et al. 2023, Cell Reports",
        "http",
        files=(RemoteFile("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7615250/supplementaryFiles",
                          "PMC7615250_supplementary.zip", dynamic=True),),
        extract=("PMC7615250_supplementary.zip",),
        members=(
            ("EMS189789-supplement-Document_S1__Figures_S1_S12___Table_S1.pdf",
             "d1ab13653ac148e68acc3f3464af90a05ad9d21aa9bb03c08023c3a5f8347551"),
            ("EMS189789-supplement-Data_S1.zip",
             "76ba1dc140420c1edf85f75777fcae8a84a40ebb0c68ddefedcb05edbaa64a54"),
        ),
        license="CC-BY-4.0 (author manuscript); article CC BY-NC-ND",
    ),
    Source(
        "randi2023_paper",
        "Randi et al. 2023 full text (PMC XML), for published counts (e.g. number of unc-31 animals)",
        "Randi et al. 2023, Nature",
        "http",
        files=(RemoteFile("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=10632145&rettype=xml",
                          "PMC10632145.xml",
                          "6096f21145bf3f8107785d94f516e0a6044af3cb443d1608143f99a6f166eed1"),),
        license="CC-BY-4.0",
    ),
]

BY_KEY = {s.key: s for s in SOURCES}
