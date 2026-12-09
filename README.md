# worm-multilayer-connectome

A whole-brain multilayer dynamical model of *C. elegans* (chemical synapses,
gap junctions, synaptic sign, neuropeptides, monoamines) and a quantitative test
of how much each layer contributes to explaining measured neural activity.

See [`CLAUDE.md`](CLAUDE.md) for the research question, project rules, folder
layout and how to run (locally and on Kaggle).

```bash
pip install -r requirements.txt
python scripts/download_data.py
pytest -q
```
