# Model findings

Compiled 2026-10-12. Every number below is measured on a benchmark named in the
row, not recalled. Sources: VMMU paper Tables 8-9, CodeSOTA OCR Power Ranking 2026,
CC-OCR leaderboard, OCR Arena (blind human-preference ELO), HuggingFace.

---

## 1. VMMU's 10 open-source models — the reproduction target

VMMU Sec A.6 evaluated 10 open-source VLMs on Integrated-MM. Mean **35.53%**
against 68.70% for proprietary.

| Family | Model | Params | E2E acc | OCR F1 | OCR CER | OCR WER |
|---|---|---|---|---|---|---|
| Aya | Vision-8B | 8B | **9.66%** | 19.53 | **229.30** | 253.09 |
| Aya | Vision-32B | 32B | 20.07% | 32.59 | 150.73 | 180.28 |
| Gemma-3 | 4B | 4B | 25.45% | 80.08 | 24.79 | 37.23 |
| Gemma-3 | 27B | 27B | 39.09% | 87.10 | 16.18 | 23.89 |
| Mistral | Small-3.2-24B | 24B | 31.88% | 84.08 | 19.39 | 28.41 |
| Mistral | Medium-3 | — | 37.78% | 88.96 | **9.08** | 16.11 |
| Llama-4 | Scout | — | below Maverick | 53.64 | 217.92 | 211.96 |
| Llama-4 | Maverick | — | above Scout | 80.90 | 48.77 | 53.91 |
| Qwen-2.5-VL | 72B | 72B | 18.49% | 89.05 | 10.73 | 18.49 |
| Qwen-2.5-VL | 32B | 32B | **52.13%** | 87.68 | 19.05 | 24.17 |
| | | | **mean 35.53%** | **70.36** | **74.59** | **84.75** |

Their A.7 conclusion: *"Open-source VLM failures are primarily driven by weak
embedded-text OCR."* The two models that cannot read (Aya-8B CER 229%,
Llama-4-Scout CER 218%) are the two that score at or below their 25.9% random
guessing baseline.

**Counter-example inside their own data:** Qwen-2.5-VL-**72B** OCRs *better* than
the 32B (10.73 vs 19.05) but scores **18.49% vs 52.13%** end-to-end. So OCR quality
does not cleanly predict accuracy even in their table. Worth stating in our paper.

---

## 2. The 8B class — where our hardware lands

| Model | CodeSOTA | CC-OCR | OCR Arena ELO | Note |
|---|---|---|---|---|
| **Qwen3-VL-8B** | — | **0.799** | **1520 (#11)** | best open 8B; 0.023 below the 235B flagship |
| Qwen2.5-VL-7B | — | 0.778 | — | |
| Qwen3-VL-8B-Thinking | — | 0.763 | — | **thinking variant, same size** |
| Qwen3-VL-4B | — | 0.762 | — | |
| Ovis2.5-9B | 75.0 (#7) | — | — | OCRBench EN = 100 |
| sail-vl2-8b | 51.5 (#16) | — | — | |
| minicpm-v-4.5-8b | 59.5 (#12) | — | — | edge-designed |
| GLM-OCR | 58.0 (#13) | — | 1390 (#16) | OmniDoc = 100 |
| Gemma-3-27B | — | — | — | VMMU's Gemma baseline |

**Reference points:** Gemini-3-Flash ELO 1782 (#2); Gemini-3-Preview beats
Qwen3-VL-8B head-to-head **78.5% across 144 battles**.

**Key reading:** Qwen3-VL-8B is the strongest open model available at this size,
and it sits within 0.023 of the 235B flagship on CC-OCR. Parameter count is not
the limiting factor here, so an 8B is a legitimate testbed rather than a
compromise.

### The finding that matters most for us

**`Qwen3-VL-8B-Thinking` exists at the same size as what we are running.**

VMMU's headline contrast is thinking vs non-thinking: **79.62% vs 60.19%**. Every
thinking closed model is currently closed to us — o3 blocked by a 458-token prompt
cap, Gemini-3.0-Pro returning QUOTA, GPT-5 blocked. Qwen3-VL-8B-Thinking would give
us a thinking model that runs locally, free, unlimited, at temperature 0.

That is the single missing axis in the reproduction, and it costs ~5 GB.

---

## 3. The 4B landscape

### Qwen3.5 family (March 2026) — a generation ahead of what VMMU used

0.8B / 2B / 4B / 9B dense, Apache 2.0, **201 languages and dialects**.

| Benchmark | GPT-5-Nano | Gemini 2.5 Flash | Qwen3.5-9B | **Qwen3.5-4B** |
|---|---|---|---|---|
| MMMU-Pro | 57.2 | 59.7 | 70.1 | 66.3 |
| MathVision | 62.2 | 52.1 | 78.9 | 74.6 |
| MathVista (mini) | 71.5 | 72.8 | 85.7 | 85.1 |

Qwen3.5-4B beats both GPT-5-Nano and Gemini 2.5 Flash across the board. Their
claim: *"Early fusion training on multimodal tokens achieves cross-generational
parity with Qwen3 and outperforms Qwen3-VL models."*

**We already hold a Qwen3.5-4B** — `D:\llms\HauhauCS\Qwen3.5-4B-Uncensored-HauhauCS-Aggressive`
plus its mmproj. It is a community finetune, not the official base, so it is a
usable proxy but should be labelled as such.

### Gemma 4 (April 2026)

E2B (2.3B eff) / E4B (4.5B eff) / 12B / 26B-A4B / 31B. E2B and E4B carry a 150M
vision encoder and a **305M audio encoder**. Natively multimodal, **35+ languages,
pre-trained on 140+**.

| Model | MMLU-Pro | MMMU-Pro | OmniDocBench ↓ | bf16 GB | **Quantized GB** |
|---|---|---|---|---|---|
| E2B | 60.0 | 43.2 | 0.496 | 4.6 | **0.8** |
| **E4B** | 69.4 | 51.4 | 0.307 | 9.0 | **2.3** |
| 12B | 77.2 | 67.7 | 0.408 | 24.0 | 7.65 |
| 26B-A4B | 82.6 | 73.2 | 0.269 | 52.0 | 16.2 |

E4B quantizes to **2.3 GB** — the cheapest genuine multimodal option available.
Critically, Gemma 4 **has a thinking mode**, which is the other route to VMMU's
thinking axis.

### Qwen3-VL-4B

CC-OCR 0.762, rank #17. Also the subject of a 2026 paper on OCR routing that
found the 4B concentrates OCR into a 4-5 layer bottleneck at L16-L20, while
Qwen3-VL-8B shows the same pattern at L17. That consistency across sizes is
reassuring for using 8B.

### Other 4B-class options

- **Moondream3** — purpose-built edge VLM, the reference for edge-feasible perception
- **MedGemma 1.5 4B** — medical vision, unlikely to help here
- **Phi-4-multimodal** — single-stage integration, OCR bottleneck at L3-L9

---

## 4. Edge and lesser-known models on HuggingFace

A sweep for small vision/OCR models with GGUF builds surfaced a whole tier of
OCR specialists that no general-purpose leaderboard covers:

| Repo | Size | Note |
|---|---|---|
| `noctrex/LightOnOCR-2-1B-ocr-soup-GGUF` | 1B | 3384 dl, most downloaded |
| `mradermacher/Nanonets-OCR2-3B-GGUF` | 3B | 2820 dl |
| `Mungert/Nanonets-OCR-s-GGUF` | 3B | 2012 dl |
| `cstr/glm-ocr-crispembed-GGUF` | — | 1788 dl |
| `Mungert/Nanonets-OCR2-3B-GGUF` | 3B | 1435 dl |
| `Mungert/OCRFlux-3B-GGUF` | 3B | 1202 dl |
| `prithivMLmods/Nanonets-OCR2-3B-AIO-GGUF` | 3B | 1162 dl |
| `prithivMLmods/Qwen2-VL-OCR-2B-Instruct-GGUF` | 2B | 1077 dl |
| `mradermacher/Qari-OCR-0.3-SNAPSHOT-VL-2B-Instruct-merged-GGUF` | 2B | 1063 dl |
| `mradermacher/typhoon-ocr1.5-3b-qat-i1-GGUF` | 3B | 1060 dl, Thai-focused |

### The two worth attention

**`Qari-OCR-2B`** is an Arabic-script OCR specialist. Arabic and Bangla are both
complex scripts — contextual shaping, ligatures, connected letterforms, and
reordering of vowel marks. Most OCR training data is Latin and CJK, so a model
built for Arabic has arguably the closest inductive bias to Bangla. If Qari-OCR
handles our conjuncts better than a general VLM, that is a finding about script
structure, not about model size.

**`Nanonets-OCR2-3B`** appears in the OCR Arena comparison set as a model others
are benchmarked against, so it is independently validated rather than
self-reported.

**Caution:** every one of these is a *dedicated OCR engine*, not a general VLM.
VMMU's experiment measures VLM OCR as one component of multimodal reasoning.
Swapping in a specialist changes the question being asked. Useful as controls or
as an upper bound on classical-engine performance, not as substitutes.

---

## 5. Download plan

Disk after deleting the three text-only models: **22.64 GB free**.

| Priority | Model | ~Size | Status |
|---|---|---|---|
| 1 | Qwen3-VL-8B + mmproj | 4.8 + 1.1 GB | **have it, running** |
| 2 | dots.ocr Q4_K_M + mmproj | ~2.7 GB | downloading |
| 3 | OvisOCR2 Q4_K_M + mmproj | ~2.5 GB | downloading |
| 4 | **Qwen3-VL-8B-Thinking** | ~5.0 GB | **highest untested value** |
| 5 | Gemma 4 E4B | 2.3 GB | cheapest, has thinking mode |
| 6 | Qwen3.5-4B (official) | ~2.5 GB | beats GPT-5-Nano on vision |
| 7 | Qari-OCR-2B | ~1.5 GB | complex-script hypothesis |

After 1-6: roughly 22.64 − 15.3 = **7.3 GB remaining**.

### Ovis2.5-9B — not obtainable

There is **no GGUF build of Ovis2.5-9B anywhere on HuggingFace**. The only Ovis2.5
GGUF is `ThePun1sher/ovis2.5-test-gguf`, which is 2B bf16 only — a different model
from the one that scored CodeSOTA #7. Downloading it would test something else and
label it wrongly.

`OvisOCR2` is the nearest available substitute: same Ovis family, OCR-specialised,
Q4_K_M available from `mradermacher`. Treat any result as OvisOCR2, not Ovis2.5-9B.

---

## 6. What no single leaderboard settles

- CodeSOTA coverage is shallow — Qwen2.5-VL-72B is **#1** there on two benchmarks
  while VMMU scored it at **18.49% end-to-end**.
- OCR Arena is blind human preference, which is not the same as character
  accuracy.
- None of these benchmarks test **Bangla**. CC-OCR claims multi-orientation and
  multilingual coverage; Qwen3-VL-8B ranks #11 on it, but our own figure is
  unknown until we run it.

The only number that matters for the paper is one we produce on our own 136
figures. Everything here is a prior on where to spend download bandwidth.
