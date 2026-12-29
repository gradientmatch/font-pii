# The font on RedactionBench's own measure (R-Score)

Written by `bench/rscore.py`.

## In short

- On the 115 business documents, the part of the set inside the font's scope, the drawn font (`pii-font`) has an R-Score of 0.639: place 3 of 12 among the tools run here on those documents, including the seven detector models placed 6 to 10 and 12 to 13 on the leaderboard (Perplexity's PII-Tracer 0.746, OpenAI's Privacy Filter 0.663, the font 0.639, CobuildX's 68M model 0.632, CobuildX's 32M model 0.629, CobuildX's 17M model 0.598, NVIDIA's GLiNER model 0.598, Fastino's GLiNER2 model 0.597, the small GLiNER model 0.457, Cloaked Sans PII 0.418, Gretel's GLiNER model 0.407, Presidio 0.394). Of the leaderboard's models down to place 13, those not run are the general-purpose language-model agents (places 1 to 5 and 11), which cannot be run here. The leaderboard publishes one figure per model over all 200 documents, so no place among its models can be given for the business documents.
- Over all 200 documents, which include the 85 technical ones that are outside the font's scope, its R-Score is 0.534: it would take place 9 among the 44 models of the data set's leaderboard.

These figures are not leaderboard entries. Read the limits below first.

## Limits

- These are our own runs of the official scorer, not leaderboard entries.
- The leaderboard tunes each model's threshold on the benchmark itself; ours are run as they are.
- Tools we ran ourselves may differ in settings from the same model on the leaderboard. The pairs on both sides: our `gliner-nvidia*` rows and "NVIDIA GLiNER PII"; our `gliner-pii-small*` rows and "Knowledgator GLiNER PII"; our `tracer*` rows and "Perplexity PII-Tracer"; our `cobuildx-17m*` rows and "CobuildX 17M"; our `cobuildx-32m*` rows and "CobuildX 32M"; our `cobuildx-68m*` rows and "CobuildX 68M"; our `privacy-filter*` rows and "OpenAI Privacy Filter"; our `gliner2-fastino*` rows and "Fastino GLiNER2 PII"; our `gliner-gretel*` rows and "Gretel GLiNER bi-large". The leaderboard's Knowledgator row links the base model, ours is the small one. The settings are not the same: our label lists and thresholds are in [BENCHMARK.md](BENCHMARK.md), section 6.
- Seen in training. pii-font-reference, pii-font, pii-font@80: not used in training; its makers read its scores, the shapes, not the text, of the wrong marks of its technical part, which led to one rule (`pam_`), and counts of the misses and wrong marks of its business part by kind of rule and by shape, which led to three rules (toll-free numbers, the last four digits, card expiry); cloaked-sans-pii, cloaked-sans-pii@80, presidio, presidio-core, presidio-canpii, presidio-canpii-core, gliner-pii-small, gliner-pii-small-core, gliner-nvidia, gliner-nvidia-core, gliner-gretel, gliner-gretel-core, tracer, tracer-core, cobuildx-17m, cobuildx-17m-core, cobuildx-32m, cobuildx-32m-core, cobuildx-68m, cobuildx-68m-core, privacy-filter, privacy-filter-core, gliner2-fastino, gliner2-fastino-core: not known.
- Every tool run here scores higher on the business documents than on all documents (by 0.03 to 0.14; the font by 0.11), so the font's place among the leaderboard's models would probably not rise if those models were scored on business documents alone.

## Business documents only

Every row run here, ordered by its mean R-Score over the business documents (academic, emails, financial, government, legal, medical, operations). The place is among the rows run here. Beside it are the means over all documents and over the technical ones (code, files, logs, terminal).

For the place among tools in "In short", each tool counts once, by its best row, and the font by the row as drawn. A row's tool is its name up to the first `-core`, `@` or `-reference` suffix, with `presidio-canpii` counted as Presidio and each model as a tool of its own.

| place | detector | type | business R-Score (115) | all documents (200) | technical (85) |
| --- | --- | --- | --- | --- | --- |
| 1 | tracer-core | Token-level | 0.746 | 0.636 | 0.488 |
| 2 | tracer | Token-level | 0.720 | 0.590 | 0.413 |
| 3 | privacy-filter | Token-level | 0.663 | 0.536 | 0.365 |
| 4 | privacy-filter-core | Token-level | 0.646 | 0.550 | 0.420 |
| 5 | pii-font-reference | Library | 0.639 | 0.534 | 0.391 |
| 5 | pii-font | Font | 0.639 | 0.534 | 0.391 |
| 7 | cobuildx-68m-core | Token-level | 0.632 | 0.559 | 0.461 |
| 8 | cobuildx-32m-core | Token-level | 0.629 | 0.566 | 0.480 |
| 9 | pii-font@80 | Font | 0.622 | 0.511 | 0.359 |
| 10 | cobuildx-68m | Token-level | 0.616 | 0.532 | 0.419 |
| 11 | cobuildx-32m | Token-level | 0.613 | 0.535 | 0.429 |
| 12 | cobuildx-17m-core | Token-level | 0.598 | 0.557 | 0.502 |
| 13 | gliner-nvidia-core | Span-level | 0.598 | 0.479 | 0.319 |
| 14 | gliner2-fastino | Span-level | 0.597 | 0.460 | 0.275 |
| 15 | cobuildx-17m | Token-level | 0.584 | 0.535 | 0.469 |
| 16 | gliner2-fastino-core | Span-level | 0.575 | 0.464 | 0.314 |
| 17 | gliner-pii-small-core | Span-level | 0.457 | 0.374 | 0.261 |
| 18 | gliner-nvidia | Span-level | 0.451 | 0.327 | 0.159 |
| 19 | cloaked-sans-pii | Font | 0.418 | 0.332 | 0.216 |
| 20 | cloaked-sans-pii@80 | Font | 0.417 | 0.324 | 0.198 |
| 21 | gliner-gretel | Span-level | 0.407 | 0.361 | 0.300 |
| 22 | gliner-gretel-core | Span-level | 0.405 | 0.371 | 0.326 |
| 23 | presidio-core | Library | 0.394 | 0.303 | 0.179 |
| 24 | presidio-canpii-core | Library | 0.378 | 0.296 | 0.185 |
| 25 | presidio | Library | 0.325 | 0.225 | 0.089 |
| 26 | gliner-pii-small | Span-level | 0.315 | 0.274 | 0.218 |
| 27 | presidio-canpii | Library | 0.306 | 0.213 | 0.086 |

## Our runs

The mean R-Score over all documents, over the business documents (academic, emails, financial, government, legal, medical, operations) and over the technical ones (code, files, logs, terminal), then over the documents of each category.

| detector | R-Score | business (115) | technical (85) | academic | code | emails | files | financial | government | legal | logs | medical | operations | terminal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pii-font-reference | 0.534 | 0.639 | 0.391 | 0.62 | 0.17 | 0.60 | 0.43 | 0.58 | 0.64 | 0.70 | 0.38 | 0.66 | 0.68 | 0.53 |
| pii-font | 0.534 | 0.639 | 0.391 | 0.62 | 0.17 | 0.60 | 0.43 | 0.58 | 0.64 | 0.70 | 0.38 | 0.66 | 0.68 | 0.53 |
| cloaked-sans-pii | 0.332 | 0.418 | 0.216 | 0.47 | 0.11 | 0.43 | 0.21 | 0.32 | 0.42 | 0.39 | 0.33 | 0.45 | 0.46 | 0.22 |
| pii-font@80 | 0.511 | 0.622 | 0.359 | 0.60 | 0.16 | 0.60 | 0.38 | 0.57 | 0.64 | 0.66 | 0.37 | 0.62 | 0.68 | 0.50 |
| cloaked-sans-pii@80 | 0.324 | 0.417 | 0.198 | 0.47 | 0.10 | 0.43 | 0.18 | 0.33 | 0.42 | 0.37 | 0.32 | 0.45 | 0.47 | 0.21 |
| presidio | 0.225 | 0.325 | 0.089 | 0.34 | 0.02 | 0.38 | 0.12 | 0.35 | 0.30 | 0.25 | 0.10 | 0.26 | 0.40 | 0.07 |
| presidio-core | 0.303 | 0.394 | 0.179 | 0.44 | 0.03 | 0.44 | 0.22 | 0.38 | 0.30 | 0.43 | 0.25 | 0.39 | 0.37 | 0.16 |
| presidio-canpii | 0.213 | 0.306 | 0.086 | 0.31 | 0.03 | 0.36 | 0.11 | 0.31 | 0.30 | 0.24 | 0.10 | 0.25 | 0.39 | 0.07 |
| presidio-canpii-core | 0.296 | 0.378 | 0.185 | 0.39 | 0.03 | 0.42 | 0.20 | 0.33 | 0.30 | 0.41 | 0.29 | 0.40 | 0.39 | 0.18 |
| gliner-pii-small | 0.274 | 0.315 | 0.218 | 0.29 | 0.06 | 0.38 | 0.32 | 0.35 | 0.36 | 0.30 | 0.17 | 0.09 | 0.43 | 0.18 |
| gliner-pii-small-core | 0.374 | 0.457 | 0.261 | 0.44 | 0.10 | 0.44 | 0.38 | 0.49 | 0.46 | 0.42 | 0.18 | 0.43 | 0.52 | 0.24 |
| gliner-nvidia | 0.327 | 0.451 | 0.159 | 0.40 | 0.12 | 0.54 | 0.23 | 0.46 | 0.46 | 0.35 | 0.10 | 0.35 | 0.62 | 0.10 |
| gliner-nvidia-core | 0.479 | 0.598 | 0.319 | 0.68 | 0.27 | 0.66 | 0.41 | 0.53 | 0.55 | 0.53 | 0.24 | 0.59 | 0.66 | 0.25 |
| gliner-gretel | 0.361 | 0.407 | 0.300 | 0.43 | 0.64 | 0.32 | 0.21 | 0.45 | 0.37 | 0.39 | 0.23 | 0.40 | 0.49 | 0.24 |
| gliner-gretel-core | 0.371 | 0.405 | 0.326 | 0.41 | 0.64 | 0.30 | 0.22 | 0.42 | 0.35 | 0.44 | 0.29 | 0.43 | 0.47 | 0.29 |
| tracer | 0.590 | 0.720 | 0.413 | 0.87 | 0.43 | 0.71 | 0.44 | 0.72 | 0.60 | 0.69 | 0.39 | 0.67 | 0.77 | 0.35 |
| tracer-core | 0.636 | 0.746 | 0.488 | 0.89 | 0.45 | 0.69 | 0.52 | 0.75 | 0.60 | 0.78 | 0.47 | 0.72 | 0.78 | 0.46 |
| cobuildx-17m | 0.535 | 0.584 | 0.469 | 0.64 | 0.50 | 0.55 | 0.43 | 0.52 | 0.45 | 0.69 | 0.45 | 0.59 | 0.63 | 0.55 |
| cobuildx-17m-core | 0.557 | 0.598 | 0.502 | 0.68 | 0.54 | 0.56 | 0.47 | 0.52 | 0.45 | 0.69 | 0.47 | 0.65 | 0.64 | 0.58 |
| cobuildx-32m | 0.535 | 0.613 | 0.429 | 0.67 | 0.43 | 0.61 | 0.40 | 0.50 | 0.54 | 0.70 | 0.33 | 0.60 | 0.69 | 0.58 |
| cobuildx-32m-core | 0.566 | 0.629 | 0.480 | 0.70 | 0.51 | 0.60 | 0.45 | 0.50 | 0.54 | 0.70 | 0.37 | 0.69 | 0.69 | 0.63 |
| cobuildx-68m | 0.532 | 0.616 | 0.419 | 0.68 | 0.42 | 0.62 | 0.38 | 0.51 | 0.57 | 0.64 | 0.38 | 0.61 | 0.70 | 0.54 |
| cobuildx-68m-core | 0.559 | 0.632 | 0.461 | 0.71 | 0.47 | 0.61 | 0.42 | 0.51 | 0.57 | 0.64 | 0.40 | 0.69 | 0.70 | 0.60 |
| privacy-filter | 0.536 | 0.663 | 0.365 | 0.79 | 0.66 | 0.66 | 0.37 | 0.60 | 0.50 | 0.76 | 0.13 | 0.70 | 0.63 | 0.31 |
| privacy-filter-core | 0.550 | 0.646 | 0.420 | 0.77 | 0.65 | 0.61 | 0.43 | 0.58 | 0.50 | 0.75 | 0.20 | 0.70 | 0.61 | 0.40 |
| gliner2-fastino | 0.460 | 0.597 | 0.275 | 0.67 | 0.16 | 0.64 | 0.34 | 0.55 | 0.59 | 0.49 | 0.21 | 0.54 | 0.73 | 0.30 |
| gliner2-fastino-core | 0.464 | 0.575 | 0.314 | 0.65 | 0.23 | 0.63 | 0.38 | 0.54 | 0.53 | 0.49 | 0.23 | 0.53 | 0.68 | 0.34 |

## With the leaderboard

A leaderboard row has its published rank. A row run here (in bold) has the place it would take among the leaderboard's models; the other rows run here are not counted.

| place | model | type | R-Score | source |
| --- | --- | --- | --- | --- |
| 1 | Claude Opus 5.5 | General-purpose agent | 0.832 | leaderboard |
| 2 | Claude Haiku 5.5 | General-purpose agent | 0.812 | leaderboard |
| 3 | GPT-6.1 Sol | General-purpose agent | 0.750 | leaderboard |
| 4 | Qwen3.8-27B agent | General-purpose agent | 0.740 | leaderboard |
| 5 | GPT-6 Luna | General-purpose agent | 0.686 | leaderboard |
| **6** | **tracer-core** | **Token-level** | **0.636** | **run here** |
| 6 | Perplexity PII-Tracer | Token-level | 0.601 | leaderboard |
| **7** | **tracer** | **Token-level** | **0.590** | **run here** |
| **7** | **cobuildx-32m-core** | **Token-level** | **0.566** | **run here** |
| **7** | **cobuildx-68m-core** | **Token-level** | **0.559** | **run here** |
| **7** | **cobuildx-17m-core** | **Token-level** | **0.557** | **run here** |
| **7** | **privacy-filter-core** | **Token-level** | **0.550** | **run here** |
| **7** | **privacy-filter** | **Token-level** | **0.536** | **run here** |
| 7 | CobuildX 17M | Token-level | 0.536 | leaderboard |
| **8** | **cobuildx-17m** | **Token-level** | **0.535** | **run here** |
| 8 | CobuildX 32M | Token-level | 0.535 | leaderboard |
| **9** | **cobuildx-32m** | **Token-level** | **0.535** | **run here** |
| **9** | **pii-font-reference** | **Library** | **0.534** | **run here** |
| **9** | **pii-font** | **Font** | **0.534** | **run here** |
| 9 | OpenAI Privacy Filter | Token-level | 0.533 | leaderboard |
| 10 | CobuildX 68M | Token-level | 0.532 | leaderboard |
| **11** | **cobuildx-68m** | **Token-level** | **0.532** | **run here** |
| **11** | **pii-font@80** | **Font** | **0.511** | **run here** |
| **11** | **gliner-nvidia-core** | **Span-level** | **0.479** | **run here** |
| 11 | Qwen3.5-9B agent | General-purpose agent | 0.469 | leaderboard |
| **12** | **gliner2-fastino-core** | **Span-level** | **0.464** | **run here** |
| **12** | **gliner2-fastino** | **Span-level** | **0.460** | **run here** |
| 12 | Fastino GLiNER2 PII | Span-level | 0.445 | leaderboard |
| 13 | Gretel GLiNER bi-large | Span-level | 0.427 | leaderboard |
| 14 | LiquidAI LFM2.5 PII | Token-level | 0.404 | leaderboard |
| 15 | Qwen3.5-4B agent | General-purpose agent | 0.393 | leaderboard |
| 16 | Bards PII v3 | Token-level | 0.390 | leaderboard |
| 17 | HydroxAI PII Masker | Token-level | 0.387 | leaderboard |
| 18 | OpenMed SuperClinical PII | Token-level | 0.381 | leaderboard |
| **19** | **gliner-pii-small-core** | **Span-level** | **0.374** | **run here** |
| **19** | **gliner-gretel-core** | **Span-level** | **0.371** | **run here** |
| 19 | Jakobhuss Gemma 270M | Specialized generator | 0.370 | leaderboard |
| **20** | **gliner-gretel** | **Span-level** | **0.361** | **run here** |
| 20 | HiveTrace GLiNER Guard uni | Span-level | 0.341 | leaderboard |
| 21 | B2NER InternLM2.5 7B | Specialized generator | 0.339 | leaderboard |
| 22 | NVIDIA GLiNER PII | Span-level | 0.339 | leaderboard |
| **23** | **cloaked-sans-pii** | **Font** | **0.332** | **run here** |
| 23 | Distil-PII Llama 3B | Specialized generator | 0.332 | leaderboard |
| **24** | **gliner-nvidia** | **Span-level** | **0.327** | **run here** |
| **24** | **cloaked-sans-pii@80** | **Font** | **0.324** | **run here** |
| 24 | Piiranha v1 | Token-level | 0.321 | leaderboard |
| 25 | Knowledgator GLiNER PII | Span-level | 0.320 | leaderboard |
| 26 | HiveTrace GLiNER Guard bi | Span-level | 0.313 | leaderboard |
| 27 | GLiNER multi-PII | Span-level | 0.309 | leaderboard |
| **28** | **presidio-core** | **Library** | **0.303** | **run here** |
| 28 | E3-JSI GLiNER PII | Span-level | 0.302 | leaderboard |
| **29** | **presidio-canpii-core** | **Library** | **0.296** | **run here** |
| 29 | Eternis Anonymizer 4B | Specialized generator | 0.281 | leaderboard |
| 30 | NuExtract 1.5 tiny | Specialized generator | 0.277 | leaderboard |
| **31** | **gliner-pii-small** | **Span-level** | **0.274** | **run here** |
| 31 | UniNER 7B all | Specialized generator | 0.270 | leaderboard |
| 32 | DeepakSiloka PII v2.1 | Token-level | 0.263 | leaderboard |
| 33 | h2oai DeBERTa PII | Token-level | 0.238 | leaderboard |
| 34 | Lakshyakh93 DeBERTa PII | Token-level | 0.238 | leaderboard |
| 35 | NuExtract 2.0 2B | Specialized generator | 0.238 | leaderboard |
| 36 | Isotonic DistilBERT v2 | Token-level | 0.232 | leaderboard |
| **37** | **presidio** | **Library** | **0.225** | **run here** |
| 37 | ai4privacy English | Token-level | 0.221 | leaderboard |
| **38** | **presidio-canpii** | **Library** | **0.213** | **run here** |
| 38 | NuExtract 2.0 4B | Specialized generator | 0.206 | leaderboard |
| 39 | Tanaos anonymizer | Token-level | 0.201 | leaderboard |
| 40 | GLiNER multi v2.1 | Span-level | 0.194 | leaderboard |
| 41 | Distil-PII Llama 1B | Specialized generator | 0.192 | leaderboard |
| 42 | ai4privacy multilingual | Token-level | 0.180 | leaderboard |
| 43 | Distil-PII Gemma 270M | Specialized generator | 0.092 | leaderboard |
| 44 | OpenPipe PII-Redact | Specialized generator | 0.092 | leaderboard |

## Run here and as published

Our runs use each model's published settings and are not the leaderboard's tuned runs: the leaderboard tunes each model's threshold on the benchmark itself. Both figures are mean R-Scores over all 200 documents; ours is of the row with all labels, and the difference is ours less the published one. The leaderboard's Knowledgator row is of the base model, ours of the small one.

| model | our row | run here | published | difference |
| --- | --- | --- | --- | --- |
| Perplexity PII-Tracer | tracer | 0.590 | 0.601 | -0.011 |
| CobuildX 17M | cobuildx-17m | 0.535 | 0.536 | -0.001 |
| CobuildX 32M | cobuildx-32m | 0.535 | 0.535 | +0.000 |
| OpenAI Privacy Filter | privacy-filter | 0.536 | 0.533 | +0.003 |
| CobuildX 68M | cobuildx-68m | 0.532 | 0.532 | +0.000 |
| Fastino GLiNER2 PII | gliner2-fastino | 0.460 | 0.445 | +0.015 |
| Gretel GLiNER bi-large | gliner-gretel | 0.361 | 0.427 | -0.066 |
| NVIDIA GLiNER PII | gliner-nvidia | 0.327 | 0.339 | -0.012 |
| Knowledgator GLiNER PII | gliner-pii-small | 0.274 | 0.320 | -0.046 |

Gretel's model scores 0.066 lower here than published and the cause was not found (a threshold tuned on the benchmark is possible); the small GLiNER row differs because the leaderboard ran the base model.

## What was run

- Data set: RedactionBench, test; revision: see data/SHA256SUMS.
- Scorer: the data set's `score.py`, score version `mandatory-credit-v1`.
- Documents: 200; invalid documents over all runs: 0.
- Predictions: the ones the benchmark saved (`build/bench/pred/`).
- To rerun: `PYTHONPATH=src:. .venv/bin/python -m bench.rscore`
