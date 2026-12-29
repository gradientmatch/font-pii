# This project's font in privaite-bench

[privaite-bench](https://github.com/crp4222/privaite-bench) (MIT) scores tools that hide personal
details. These files add this project's font to it and compare it with the tools already there.
The benchmark itself is not part of this project: unpack it, at the commit named in
`docs/PRIVAITE-BENCH.md`, in `data/external/privaite-bench/`, with that commit id in `.commit`.

```sh
bench/privaite/run.sh
```

writes `docs/PRIVAITE-BENCH.md`.

| File | What it does |
|---|---|
| `pii_font_system.py` | the font as drawn (HarfBuzz) as a benchmark system, `pii_font` |
| `pii_font_reference_system.py` | the plain Python reference, `pii_font_reference` |
| `install.sh` | links both into `pbench/systems/`, adds their entries to `pbench/registry.py`, and links `.venvs/pii_font` to the project's `.venv` |
| `run.sh` | installs, fetches what is missing, runs the two systems, writes the comparison |
| `compare.py` | the comparison over seven corpora, with the benchmark's scoring functions unchanged |

The network is needed only the first time, to build the benchmark's `harness` environment and to
download the public corpora (kept in `~/.cache/privaite-bench/`). The other systems are never
installed or run. PIILO, the eighth corpus, needs a personal Kaggle login and is left out.

The corpora are test data: do not write detector rules from them or look at which of their
documents the font gets wrong.
