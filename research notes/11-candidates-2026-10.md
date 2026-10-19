# Candidate models to test — surveyed 2026-10-19

Filtered hard against this project's constraints: **image→text OCR**, **GGUF + llama.cpp**
(the only runtime we have), **≤ ~6 GB at Q4** for the 8 GB GTX 1080, and **actual Bengali
capability**.

## The governing insight from this survey

**OCR-specialist models are trained on Latin- and Chinese-centric document corpora. General
VLMs have genuinely multilingual pretraining that includes Indic scripts.**

Evidence gathered:

- **LightOnOCR** paper, §5.3, says outright: *"multilingual performance outside of European /
  Latin-script languages is not fully supported: our training mix and normalization pipeline
  prioritize Latin-script documents"*, and non-Latin scripts "can exhibit degraded fidelity or
  inefficient tokenization."
- **Nanonets-OCR2** lists "English, Chinese, French, Spanish, Portuguese, German, Italian,
  Russian, Japanese, Korean, Arabic, and many more" — Bengali unlisted but the Qwen2.5-VL
  backbone carries genuine Indic coverage.
- **RapidOCR**, already measured: **0 of 1,478 Bangla words** while reading 70.2% of Latin. The
  extreme case of the pattern.

This reframes our existing result. `qwen3vl-8b` beating `dots.ocr` on Bangla sentence-level
metrics is not a curiosity — it is what the coverage argument predicts. **The
specialist-vs-general question resolves differently by script**, and Bangla is precisely the
case where the general model wins.

That makes the next round a test of a mechanism, not just a leaderboard update.

## Tier 1 — run these

### 1. Qwen3.5-9B — best shot at beating the current leader

| | |
|---|---|
| HF | `jc-builds/Qwen3.5-9B-VLM-Q4_K_M-GGUF`, `unsloth/Qwen3.5-9B-GGUF`, `bartowski/Qwen_Qwen3.5-9B-GGUF` |
| size | Q4_K_M ≈ 5.7–6.0 GB (bartowski Q4_K_S 5.86 GB) |
| OCRBench v2.1 | **66.64 / 71.88** (en/zh) — vs Qwen3-VL-8B's 54.36 / 70.56 |
| languages | 201 claimed; Apache-2.0 |

**Architecture change worth noting.** Qwen3.5 is **early-fusion natively multimodal** — vision
is trained jointly, not bolted on. There is no separate "VL" variant; the official GGUF carries
441 vision tensors inline. Every model we have benchmarked so far used the older separate
mmproj design, so this tests whether early fusion helps on figure OCR.

**Why it matters most:** same family as our current leader, one generation newer, and the
published OCRBench gap over Qwen3-VL-8B is large. If our Bangla result tracks the published
one, the leader changes.

**Risk — VRAM.** 6 GB of weights against 8 GB leaves little for KV. Must use `-ctk q8_0
-ctv q8_0`. Note `unsloth/Qwen3.5-9B-MTP-GGUF` documents that **`-np > 1` and `--mmproj` are
not yet supported with MTP** — pick a non-MTP build or verify.

### 2. Nanonets-OCR2-3B — the decisive specialist test

| | |
|---|---|
| HF | `mradermacher/Nanonets-OCR2-3B-GGUF`, `prithivMLmods/Nanonets-OCR2-3B-AIO-GGUF` |
| size | Q4_K_M 2.0 GB + mmproj-Q8_0 0.9 GB = **2.9 GB** |
| backbone | Qwen2.5-VL-3B-Instruct |
| licence | Apache-2.0 |

Ranked #5 on the Nanonets IDP leaderboard (81.8 for OCR2+; the 3B is weaker but open).

**This is the experiment that tests the coverage hypothesis directly.** dots.ocr was a
Qwen2.5-VL-7B fine-tune with Latin-centric data and lost to a general VLM on Bangla. Nanonets
is a Qwen2.5-VL-3B fine-tune claiming broad multilingual coverage.

- If it **beats** dots.ocr on Bangla → the differentiator is data coverage, not specialisation.
- If it **loses** to both → specialisation itself is the problem on Bangla figures.

Either outcome is publishable. Only 2.9 GB, so it is also the cheapest run in the set.

**Prediction: Nanonets should score materially above dots.ocr on Bangla**, because its Qwen
backbone carries Indic pretraining that dots.ocr's training mix discarded.

### 3. Qwen3.5-4B — cheapest generation test

~2.6 GB at Q4, same family as our existing `qwen3.5-4b-hauhaucs`. Isolates
generation-vs-architecture from size, and runs two models side by side on the card.

## Tier 2 — run only if the above leave a gap

### 4. LightOnOCR-2-1B — deliberately predicted to fail

| | |
|---|---|
| HF | `staghado/LightOnOCR-2-1B-Q4_K_M-GGUF`, `wangjazz/LightOnOCR-2-1B-gguf` |
| size | 378 MB LM + 429 MB mmproj = **~0.8 GB** |
| OlmOCR-Bench | **83.2** — SOTA-class at 1B |

Its own paper states non-Latin support is degraded. **Run it because I expect it to fail on
Bangla.** A model that is state-of-the-art on English and reads zero Bengali is a much sharper
demonstration of the coverage argument than another model that quietly works — and it costs
under a gigabyte.

Caveat: *"this model only accepts images, no text prompts."* Our harness sends a prompt, so it
may need a special case.

## Considered and not shortlisted

| model | reason |
|---|---|
| **dots.mocr** | Best open-source Elo (1124.7) in the Multimodal OCR survey, and the successor to the dots.ocr we deleted. Strong candidate — **but GGUF availability unconfirmed.** Check first. |
| olmOCR-2 (7B) | Viable size, ACL 2026 demo paper, but Qwen2.5-VL-7B backbone |
| MonkeyOCR-pro-3B, PaddleOCR-VL, DeepSeek-OCR2, HunyuanOCR, GLM-4.6V-Flash, InternVL3.5-8B, Infinity-Parser-7B | GGUF + mmproj availability not confirmed |
| Chandra OCR (8B), GutenOCR (3B/7B) | Academic releases; GGUF unconfirmed |
| MOSS-Image | Rejected earlier — text→image, wrong direction entirely |

## Sizing reality on the 8 GB card

Windows holds ~1,400 MiB unattributed under WDDM, so usable headroom is **~6,700 MiB**, not
8,192. Budget accordingly and always pass `-ctk q8_0 -ctv q8_0`.

| model | weights | mmproj | total | fits? |
|---|---|---|---|---|
| Nanonets-OCR2-3B | 2.0 GB | 0.9 GB | 2.9 GB | comfortably |
| Qwen3.5-4B | ~2.6 GB | inline | 2.6 GB | comfortably |
| LightOnOCR-2-1B | 0.4 GB | 0.4 GB | 0.8 GB | trivially |
| Qwen3.5-9B | ~6.0 GB | inline | 6.0 GB | tight, quantised KV required |

## Pre-registered predictions

Stated before running, so the result is a test and not a story written afterwards:

1. **Qwen3.5-9B > Qwen3-VL-8B** on Bangla, tracking its published OCRBench gap.
2. **Nanonets-OCR2-3B > dots.ocr** on Bangla, because its backbone retains Indic pretraining.
3. **LightOnOCR-2-1B performs poorly despite SOTA English numbers**, because its training mix
   is Latin-centric.
4. Prediction 2 failing would falsify the coverage hypothesis and is the most informative
   single outcome available.