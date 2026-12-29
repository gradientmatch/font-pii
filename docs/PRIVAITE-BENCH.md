# The font in an outside benchmark (privaite-bench)

Written by `bench/privaite/compare.py`; run `bench/privaite/run.sh` to remake it.

## In short

- The six corpora inside the font's scope (all but Privy, which is developer formats): the font fully masks 58.5% [57%, 60%] of direct identifiers (place 11 of 22), with precision 69.5% (place 16 of 22).
- All seven corpora, with Privy included: the font fully masks 59.4% [57%, 61%] of direct identifiers (place 11 of 22), with precision 64.4% (place 18 of 22) and F2 38.8% (place 17 of 22).
- English documents only: the font fully masks 63.4% [60%, 67%] of direct identifiers (place 10 of 22), with precision 84.0% (place 6 of 22) and F2 41.5% (place 17 of 22).

These figures are not the benchmark's official leaderboard. Read the limits below first.

## Limits

- The official leaderboard is over **eight** corpora; this comparison is over **seven**. PIILO (student essays, real text) is left out: it can only be downloaded from Kaggle with a personal login. Every system here is rescored over the same seven, so the order can differ from the official one.
- This project's name model was trained on the training parts of TAB (since 2026-12-26), Nemotron-PII and Gretel EN, three of the seven corpora (the benchmark uses their test parts). Its makers also read its scores on test parts of all three while choosing between versions (see `docs/BENCHMARK.md`), so those three are not unseen data for this project. The column "Without TAB, Nemotron and Gretel EN" leaves them out. Some other systems also trained on some of these corpora; the benchmark's `METHODOLOGY.md` lists them.
- The font is made for English and US/Canada formats. It ignores the document language, and four of the corpora have documents in other languages.
- Privy is developer formats (JSON, SQL, HTML and the like). The font is made for business and legal documents, so this corpus is outside its scope (`docs/BENCHMARK.md`). That was decided on 2026-12-25, after these figures were known, so every figure over seven corpora stays, and the ones without Privy are given beside them.
- The benchmark is maintained by the author of PrivAiTe, one of the systems in it (its readme says so).
- Latency was measured only for this project's systems, on this machine (Apple M5, 32 GB, load average 1.7 at the start) while other work was running, so it is indicative only. Every other latency comes from the benchmark's own machine (its readme says Apple M1 Pro) and is not comparable. The font's time includes starting one `hb-shape` process per document, which an application that draws the font does not do.

## What was run

- Benchmark: privaite-bench at commit `4d43921be09fc5870e6ad6276d6411d31ef122bb`, unpacked in `data/external/privaite-bench/`.
- Corpora (7): tab, mapa, openpii, nemotron, gretel_en, gretel_fin, privy; downloaded and selected by the benchmark's own `pbench.sources`, which checks every file against a pinned sha256.
- Suite: text only. The structured (agent request) suite needs a request-level integration, which a font does not have.
- Font: `build/PIIMono.ttf`, 1,993,708 bytes, sha256 `87be91425f9b7fd06c569bd484751139edcda62dc75e822c8d18cc35085799c5`.
- Project: commit `cc1ae6aba1b7a8ee2ce73e7f704dc8fe0b944cd1`, with uncommitted changes. hb-shape (HarfBuzz) 12.2.0.
- Listed as kind "library": the benchmark's choices are request integration, text library and standalone model, and the font is a packaged detector (rules and a small name model), neither a request integration nor a bare model.
- The benchmark lists 25 systems; 21 are scored on text and are compared here. The others work only on whole requests.
- The other 21 systems were not run here: their figures are recomputed from the outcomes the benchmark stores for them.
- Check on this script: 882 per-corpus figures of those 21 systems, recomputed here, are equal to the ones in the benchmark's committed `results/summary.json`.
- Errors on this project's systems: pii-font (font as drawn) 0, pii-font (Python reference) 0 documents.

## All systems, without Privy

Macro average over the six corpora inside the font's scope, ordered by the direct identifiers fully masked. `#` numbers the benchmark's own systems; this project's rows (in bold) are placed by value and not numbered.

| # | System | Kind | Direct identifiers fully masked without Privy | Precision without Privy |
|---|---|---|---|---|
| 1 | PrivAiTe 0.8.5 (minilm, opt-in) | request integration | 90.0% | 88.0% |
| 2 | PrivAiTe MiniLM (model alone, ONNX) | model | 89.8% | 93.4% |
| 3 | PrivAiTe 0.8.5 (ultrafast, opt-in) | request integration | 89.7% | 91.7% |
| 4 | PrivAiTe 0.8.5 (max) | request integration | 86.5% | 71.1% |
| 5 | NVIDIA GLiNER-PII | model | 78.7% | 77.0% |
| 6 | GLiNER multi PII v1 | model | 78.2% | 68.0% |
| 7 | GLiNER2 PII (fastino) | model | 73.4% | 85.4% |
| 8 | PrivAiTe 0.8.5 (onnx, default) | request integration | 70.6% | 81.4% |
| 9 | openai/privacy-filter (model alone) | model | 65.2% | 85.2% |
| 10 | Microsoft Presidio 2.2.364 | library | 59.9% | 73.1% |
| - | **pii-font (font as drawn)** | library | 58.5% | 69.5% |
| - | **pii-font (Python reference)** | library | 58.5% | 69.5% |
| 11 | Guardrails AI GuardrailsPII 1.0.8 | library | 57.4% | 70.9% |
| 12 | Piiranha v1 | model | 56.5% | 91.0% |
| 13 | OpenMed 3.0 (privacy-filter-multilingual) | library | 55.1% | 82.8% |
| 14 | Kiji Privacy Proxy 1.6.4 (Dataiku) | request integration | 49.8% | 88.5% |
| 15 | occludra/AISG gateway (e948e23) | request integration | 49.7% | 60.4% |
| 16 | PrivAiTe 0.8.5 (light) | request integration | 49.3% | 65.6% |
| 17 | LLM Guard 0.3.16 Anonymize | library | 40.2% | 68.9% |
| 18 | Kiji PII (Dataiku, ONNX) | model | 30.9% | 76.7% |
| 19 | DataFog 4.9 (+ its LiteLLM guardrail) | request integration | 16.6% | 91.2% |
| 20 | scrubadub 2.0.1 | library | 9.4% | 60.3% |
| 21 | LangChain 1.4 PIIMiddleware | request integration | 6.9% | 68.2% |

## All systems, seven corpora

Macro average: every corpus weighs the same. Brackets are the 95% interval (the benchmark's document bootstrap). `#` numbers the benchmark's own systems; this project's rows (in bold) are placed by value and not numbered. `=` marks a system statistically tied with #1. The last column is the benchmark's published headline over its eight corpora.

| # | System | Kind | Direct identifiers fully masked | Real text (TAB, MAPA) | Without TAB, Nemotron and Gretel EN | Char recall | Precision | F2 | Latency p50 | Without Privy | Precision without Privy | Official, 8 corpora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | PrivAiTe 0.8.5 (minilm, opt-in) | request integration | 90.4% [89%, 92%] | 79.1% | 92.2% | 91.0% | 86.0% | 89.8% | 27 ms | 90.0% | 88.0% | 90.6% |
| 2 | PrivAiTe MiniLM (model alone, ONNX) | model | 90.2% [89%, 91%] | 78.8% | 92.1% | 90.0% | 91.2% | 90.1% | 26 ms | 89.8% | 93.4% | 90.4% |
| 3 | PrivAiTe 0.8.5 (ultrafast, opt-in) | request integration | 90.1% [89%, 91%] | 78.5% | 91.9% | 90.2% | 89.4% | 89.8% | 8.8 ms | 89.7% | 91.7% | 90.3% |
| 4 | PrivAiTe 0.8.5 (max) | request integration | 86.8% [85%, 88%] | 74.8% | 88.9% | 72.7% | 65.9% | 70.2% | 190 ms | 86.5% | 71.1% | 87.5% |
| 5 | NVIDIA GLiNER-PII | model | 79.3% [78%, 81%] | 81.8% | 77.4% | 79.2% | 71.9% | 76.1% | 349 ms | 78.7% | 77.0% | 80.2% |
| 6 | GLiNER multi PII v1 | model | 76.1% [74%, 78%] | 73.1% | 77.1% | 76.8% | 63.7% | 72.1% | 150 ms | 78.2% | 68.0% | 78.0% |
| 7 | GLiNER2 PII (fastino) | model | 74.3% [72%, 76%] | 60.1% | 74.0% | 66.1% | 78.7% | 67.0% | 181 ms | 73.4% | 85.4% | 75.5% |
| 8 | PrivAiTe 0.8.5 (onnx, default) | request integration | 71.5% [69%, 73%] | 45.5% | 65.4% | 65.6% | 75.3% | 66.3% | 90 ms | 70.6% | 81.4% | 72.3% |
| 9 | openai/privacy-filter (model alone) | model | 66.2% [64%, 68%] | 36.7% | 60.5% | 55.2% | 78.5% | 56.7% | 109 ms | 65.2% | 85.2% | 66.6% |
| 10 | Guardrails AI GuardrailsPII 1.0.8 | library | 59.7% [58%, 62%] | 37.3% | 58.9% | 49.3% | 68.2% | 50.8% | 110 ms | 57.4% | 70.9% | 60.6% |
| - | **pii-font (font as drawn)** | library | 59.4% [57%, 61%] | 42.8% | 46.7% | 36.7% | 64.4% | 38.8% | 11 ms (here) | 58.5% | 69.5% | not run |
| - | **pii-font (Python reference)** | library | 59.4% [57%, 61%] | 42.8% | 46.7% | 36.7% | 64.4% | 38.8% | 3.7 ms (here) | 58.5% | 69.5% | not run |
| 11 | Microsoft Presidio 2.2.364 | library | 58.4% [56%, 60%] | 64.8% | 53.6% | 57.7% | 70.4% | 59.5% | 21 ms | 59.9% | 73.1% | 61.6% |
| 12 | Piiranha v1 | model | 54.5% [52%, 57%] | 51.9% | 55.7% | 38.3% | 86.1% | 42.2% | 98 ms | 56.5% | 91.0% | 52.9% |
| 13 | Kiji Privacy Proxy 1.6.4 (Dataiku) | request integration | 53.3% [51%, 55%] | 33.3% | 53.7% | 44.7% | 82.3% | 47.4% | 346 ms | 49.8% | 88.5% | 49.6% |
| 14 | OpenMed 3.0 (privacy-filter-multilingual) | library | 51.5% [50%, 53%] | 48.9% | 40.2% | 58.1% | 77.4% | 61.0% | 3515 ms | 55.1% | 82.8% | 54.7% |
| 15 | PrivAiTe 0.8.5 (light) | request integration | 47.3% [45%, 49%] | 46.8% | 42.6% | 61.2% | 63.2% | 60.5% | 13 ms | 49.3% | 65.6% | 47.8% |
| 16 | occludra/AISG gateway (e948e23) | request integration | 47.0% [45%, 49%] | 57.8% | 43.2% | 32.2% | 59.0% | 32.9% | 26 ms | 49.7% | 60.4% | 50.8% |
| 17 | LLM Guard 0.3.16 Anonymize | library | 41.3% [39%, 43%] | 29.0% | 40.8% | 29.3% | 60.6% | 30.4% | 111 ms | 40.2% | 68.9% | 43.3% |
| 18 | Kiji PII (Dataiku, ONNX) | model | 29.4% [28%, 31%] | 12.8% | 25.8% | 37.4% | 68.6% | 40.0% | 27 ms | 30.9% | 76.7% | 32.9% |
| 19 | DataFog 4.9 (+ its LiteLLM guardrail) | request integration | 17.6% [16%, 19%] | 0.0% | 14.5% | 17.4% | 87.9% | 20.3% | 0.2 ms | 16.6% | 91.2% | 15.7% |
| 20 | scrubadub 2.0.1 | library | 9.6% [9%, 11%] | 0.0% | 7.9% | 11.4% | 65.9% | 13.5% | 0.2 ms | 9.4% | 60.3% | 9.4% |
| 21 | LangChain 1.4 PIIMiddleware | request integration | 7.0% [6%, 8%] | 0.0% | 6.0% | 10.1% | 72.4% | 12.0% | 0.1 ms | 6.9% | 68.2% | 7.0% |

## All systems, English documents only

Only documents marked English: tab 127, mapa 28, openpii 30, nemotron 200, gretel_en 200, gretel_fin 30, privy 300 (915 of 1,407 documents). Macro average over the same seven corpora.

| # | System | Kind | Direct identifiers fully masked | Real text (TAB, MAPA) | Without TAB, Nemotron and Gretel EN | Char recall | Precision | F2 | Latency p50 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PrivAiTe 0.8.5 (minilm, opt-in) | request integration | 91.4% [89%, 93%] | 75.9% | 94.1% | 92.8% | 84.5% | 90.8% | 21 ms |
| 2 | PrivAiTe 0.8.5 (ultrafast, opt-in) = | request integration | 91.4% [89%, 93%] | 75.6% | 94.1% | 91.8% | 90.1% | 91.2% | 7.7 ms |
| 3 | PrivAiTe MiniLM (model alone, ONNX) = | model | 91.4% [89%, 93%] | 75.6% | 94.1% | 91.8% | 92.7% | 91.8% | 20 ms |
| 4 | PrivAiTe 0.8.5 (max) | request integration | 88.9% [86%, 91%] | 77.2% | 92.6% | 76.3% | 66.4% | 73.0% | 152 ms |
| 5 | NVIDIA GLiNER-PII | model | 82.2% [80%, 85%] | 83.5% | 82.4% | 80.8% | 73.2% | 77.8% | 315 ms |
| 6 | PrivAiTe 0.8.5 (onnx, default) | request integration | 76.9% [72%, 80%] | 54.1% | 74.9% | 70.7% | 75.4% | 70.6% | 73 ms |
| 7 | GLiNER multi PII v1 | model | 75.4% [72%, 78%] | 74.3% | 75.8% | 75.4% | 62.7% | 70.8% | 129 ms |
| 8 | GLiNER2 PII (fastino) | model | 73.7% [71%, 78%] | 50.9% | 72.9% | 66.2% | 79.7% | 67.2% | 161 ms |
| 9 | openai/privacy-filter (model alone) | model | 71.3% [66%, 75%] | 45.6% | 69.6% | 55.2% | 82.6% | 56.7% | 90 ms |
| - | **pii-font (font as drawn)** | library | 63.4% [60%, 67%] | 45.5% | 53.7% | 38.2% | 84.0% | 41.5% | 9.0 ms (here) |
| - | **pii-font (Python reference)** | library | 63.4% [60%, 67%] | 45.5% | 53.7% | 38.2% | 84.0% | 41.5% | 2.5 ms (here) |
| 10 | Microsoft Presidio 2.2.364 | library | 60.4% [57%, 64%] | 62.3% | 57.1% | 63.5% | 72.1% | 64.3% | 15 ms |
| 11 | Kiji Privacy Proxy 1.6.4 (Dataiku) | request integration | 59.7% [56%, 63%] | 47.5% | 64.9% | 48.7% | 82.8% | 51.5% | 347 ms |
| 12 | Guardrails AI GuardrailsPII 1.0.8 | library | 59.6% [57%, 63%] | 34.1% | 58.7% | 50.6% | 66.6% | 51.6% | 93 ms |
| 13 | OpenMed 3.0 (privacy-filter-multilingual) | library | 57.9% [55%, 61%] | 61.5% | 51.3% | 65.3% | 78.2% | 67.2% | 3383 ms |
| 14 | Piiranha v1 | model | 55.9% [53%, 60%] | 50.2% | 58.2% | 40.2% | 88.8% | 44.2% | 87 ms |
| 15 | occludra/AISG gateway (e948e23) | request integration | 50.3% [47%, 54%] | 61.2% | 49.1% | 32.8% | 77.0% | 36.6% | 17 ms |
| 16 | PrivAiTe 0.8.5 (light) | request integration | 50.3% [47%, 53%] | 51.5% | 47.9% | 67.0% | 62.7% | 64.1% | 9.7 ms |
| 17 | LLM Guard 0.3.16 Anonymize | library | 43.6% [40%, 47%] | 31.5% | 44.8% | 28.3% | 63.6% | 29.0% | 87 ms |
| 18 | Kiji PII (Dataiku, ONNX) | model | 31.9% [29%, 35%] | 13.4% | 30.2% | 40.6% | 71.5% | 42.7% | 18 ms |
| 19 | DataFog 4.9 (+ its LiteLLM guardrail) | request integration | 18.8% [17%, 21%] | 0.0% | 16.6% | 18.2% | 87.7% | 21.2% | 0.1 ms |
| 20 | scrubadub 2.0.1 | library | 9.7% [8%, 11%] | 0.0% | 8.1% | 11.4% | 62.9% | 13.4% | 0.2 ms |
| 21 | LangChain 1.4 PIIMiddleware | request integration | 7.2% [6%, 8%] | 0.0% | 6.5% | 10.1% | 70.1% | 11.9% | 0.1 ms |

## This project, per corpus

† the name model saw the training part of this corpus.

### pii-font (font as drawn)

| Corpus | Documents | English | Direct spans | Direct identifiers fully masked | Char recall | Precision | F2 | Quasi fully masked |
|---|---|---|---|---|---|---|---|---|
| tab † | 127 | 127 | 378 | 60.3% [55%, 65%] | 14.6% | 97.8% | 17.6% | 11.7% |
| mapa | 190 | 28 | 357 | 25.2% [19%, 33%] | 9.3% | 5.6% | 8.3% | 0.6% |
| openpii | 210 | 30 | 1053 | 49.5% [46%, 53%] | 42.4% | 69.5% | 46.0% | 5.1% |
| nemotron † | 200 | 200 | 895 | 87.4% [85%, 90%] | 42.7% | 99.7% | 48.2% | 2.1% |
| gretel_en † | 200 | 200 | 754 | 81.2% [78%, 84%] | 70.3% | 97.3% | 74.4% | 3.6% |
| gretel_fin | 180 | 30 | 703 | 47.4% [42%, 53%] | 35.7% | 46.9% | 37.5% | 3.6% |
| privy | 300 | 300 | 236 | 64.8% [58%, 71%] | 41.8% | 34.0% | 40.0% | 8.9% |

### pii-font (Python reference)

| Corpus | Documents | English | Direct spans | Direct identifiers fully masked | Char recall | Precision | F2 | Quasi fully masked |
|---|---|---|---|---|---|---|---|---|
| tab † | 127 | 127 | 378 | 60.3% [55%, 65%] | 14.6% | 97.8% | 17.6% | 11.7% |
| mapa | 190 | 28 | 357 | 25.2% [19%, 33%] | 9.3% | 5.6% | 8.3% | 0.6% |
| openpii | 210 | 30 | 1053 | 49.5% [46%, 53%] | 42.4% | 69.5% | 46.0% | 5.1% |
| nemotron † | 200 | 200 | 895 | 87.4% [85%, 90%] | 42.7% | 99.7% | 48.2% | 2.1% |
| gretel_en † | 200 | 200 | 754 | 81.2% [78%, 84%] | 70.3% | 97.3% | 74.4% | 3.6% |
| gretel_fin | 180 | 30 | 703 | 47.4% [42%, 53%] | 35.7% | 46.9% | 37.5% | 3.6% |
| privy | 300 | 300 | 236 | 64.8% [58%, 71%] | 41.8% | 34.0% | 40.0% | 8.9% |

## How to rerun

```sh
bench/privaite/run.sh
```

It installs the two systems into the unpacked benchmark, builds the harness environment and downloads the corpora only if they are missing, throws away the earlier outcomes of this project's systems (so a rebuilt font is scored afresh), runs them, and writes this file. It needs `uv`, `hb-shape` and the project's `.venv`. See `bench/privaite/README.md`.
