# Related Work — Notes and Build-On Plan

**Compiled 2026-10-12.** Read to fix our contribution claim (now **B**: *first Bangla benchmark
to run VMMU's four-format ablation*) before any further execution.

Corpus in `papers/` (9 papers, text extracted to `papers/text/`). VMMU itself is local as
`2508.13680v4.pdf`.

---

## 1. What already exists in Bangla multimodal evaluation

| Paper | Scale | Images from | Question type | 4-option MCQ? | Format ablation? |
|---|---|---|---|---|---|
| **Bengali VQA v1** (Islam 2022) | 5,000 Q | English VQA v1 | binary yes/no | ✗ | ✗ |
| **Bengali CLEVR** (Islam 2022) | 12,291 Q | English CLEVR | WH | ✗ | ✗ |
| **Bengali VQA 2.0** (Rafi 2022) | 13,046 Q | English VQA v2.0 | binary yes/no | ✗ | ✗ |
| **CVQA** (Bangla subset) | 286 Q | Bangla | WH | ✗ | ✗ |
| **ChitroJera** (ECML PKDD 2025) | 15,292 Q | Bangla | WH | ✗ | ✗ |
| **Bangla-Bayanno** (2025) | 52,650 Q | Bangla, translated | nominal/quant/polar | ✗ | ✗ |
| **BanglaVerse** (2026) | 1,152 img → 32.2K artifacts | Bangla, 9 domains | VQA + captioning | ✗ | ✗ |
| **BVQA** (IEEE Access 2025) | 17,800 Q | Bangla | open-ended | ✗ | ✗ |
| **Med-VQA / VQA Bengali 1.0** | 7,170 / 3,728 | mixed | binary | ✗ | ✗ |

**The gap is now evidenced, not asserted.** ChitroJera's own Table 1 states every prior Bangla
VQA dataset is *"built on top of the existing English VQA datasets"* with images from
`English` sources, annotated by Google Translate or manual translation. That is the
translation trap VMMU already demonstrated (−2.3 pp when translating *into* English), and it
means the entire Bangla VQA literature measures translation quality, not Bangla capability.

### What none of them do
1. **No 4-option MCQ.** Binary yes/no or WH only. Our instructor's mandated format is
   `image + question + MCQ + description`.
2. **No format ablation.** Nobody has run VMMU's four-way question-representation comparison in
   Bangla. *This is our contribution (B).*
3. **No exam figures.** Their images are natural photographs and synthetic CLEVR renders. Ours
   are textbook diagrams with labels scattered around a drawing — the exact case where OCR
   breaks down.
4. **No `visual_type` labels.** We have these from collection day.

---

## 2. Direct comparators for our OCR experiment

### IndicVisionBench (arXiv 2511.04727) — the closest thing in existence
- **IVB-OCR: 876 images** across 10 Indic languages incl. Bengali. Pipeline: 4,117 raw →
  OCR-quality filter → 3,502 human-corrected → 876 final.
- **Metrics are exactly ours**: ANLS (word + char), WER, CER, all Levenshtein-based, following
  **OCRBench v2**. They also report BLEU and **RIBES** for translation (RIBES is Indic-aware and
  a better choice than plain BLEU for Bangla — adopt it if we add a translation experiment).
- **Bengali OCR results (WER / CER):**

  | Model | WER ↓ | CER ↓ |
  |---|---|---|
  | LLaMA-4 | 31.52 | 13.21 |
  | **Gemma-3** | **42.15** | **24.41** |
  | GPT-4o | 55.51 | 32.68 |
  | Chitrarth-1 | 96.16 | 84.65 |
  | Gemini-2.5 | best ANLS (0.87 / 44.51) | |

- **Their stated finding that matches ours**: Gemma-3 is *notably weak in Bengali* relative to its
  Kannada/Telugu numbers. Cross-script degradation on Indic text is documented prior art.
- **Their warning we must copy**: LLaMA-4 emits *repetition to maximum length*, which "can
  over-penalize models", and they report the proportion of instances exceeding WER 1 as a
  separate table. **This is the same degenerate-output failure as dots.ocr returning
  `completion_tokens: 2`.** We must report an output-degeneracy rate, not just mean CER — a
  model that emits nothing scores CER 100 and drags a mean.
- Scale comparison: their 876 spans 10 languages (~88/lang). Our **136 is larger per language**
  and on harder content (scattered diagram labels vs clean documents).

### BanglaVerse (arXiv 2603.21165)
- 1,152 curated images, 9 cultural domains, 4 languages, 5 Bangla dialects, ~32.2K artifacts.
- Models: Gemma3-4B/12B/27B, Qwen2.5-VL-7B, **Qwen3-VL-8B**, GPT-4.1-mini.
- Protocols: zero-shot, few-shot, chain-of-thought, with strict "answer in source language" prompts.
- **Key finding: evaluating only standard Bangla OVERESTIMATES capability** — performance drops
  under dialectal variation. *This is a strong argument for keeping our dataset standard-Bangla
  only and stating it as a limitation, rather than claiming dialect coverage.*
- Their own comparison table lists Bengali VQA / Bengali CLEVR / Bengali VQA 2.0 — corroborates §1.

### Bangla-Bayanno (arXiv 2508.19887)
- 52,650 QA over ~4,750 images, LLM-assisted translation refinement. Largest Bangla VQA set.
- Mostly a scale/translation-quality contribution. Cite in related work; no method to borrow.

### M3-VQA (ACL 2026 long paper)
- 16 MLLMs under three settings: no external knowledge, gold evidence, retrieval-augmented.
- Relevant for the "adversarial questions" and evidence-grounded evaluation protocol.

### LinguaMark (arXiv 2507.07274)
- 6,875 image-text pairs, 11 languages incl. Bengali. Metrics: Bias, Answer Relevancy,
  Faithfulness. Evaluated GPT-4o, Gemini-2.5 Flash, Qwen2.5-Vision, **Aya-Vision-8B**.
- Open-ended VQA. Useful if we ever want a non-MCQ comparability check.

---

## 3. How we build on each — concrete actions

| # | Action | Rests on | Why |
|---|---|---|---|
| 1 | **Reframe contribution** as (B) four-format ablation for Bangla | ChitroJera Table 1, BanglaVerse Table 1 | Two independent 2025–26 papers document the gap. Quote them. |
| 2 | **Add ANLS-W / ANLS-C** to our metric set alongside BLEU/F1/CER/WER | IndicVisionBench | Their OCR protocol. Reviewers will expect it; it is cheaper than BLEU. |
| 3 | **Report output-degeneracy rate** (fraction of figures with empty/looping output) | IndicVisionBench LLaMA-4 note | Directly addresses the dots.ocr 21/136 empty-response bug. Prevents a degenerate model from silently skewing means. |
| 4 | **Adopt RIBES** if we run the translation experiment | IndicVisionBench | BLEU under-serves Indic morpho-conjuncts; we already normalise conjuncts for CER. |
| 5 | **Cite Bengali OCR baselines** (Gemma-3 42.15/24.41, LLaMA-4 31.52/13.21) as the reference point for our dots.ocr 64.0 CER | IndicVisionBench Table 4 | Our figures are harder than clean documents; say so with their number rather than only VMMU's Vietnamese 6.59. |
| 6 | **State standard-Bangla-only as a limitation**, citing BanglaVerse's dialect-drop finding | BanglaVerse | Turns a weakness into an evidenced, citable scoping decision. |
| 7 | **Keep the translation-caveat argument**: all prior Bangla VQA is translated from English | ChitroJera Table 1 | Strengthens our Bangla-native claim and connects to VMMU's own −2.3 pp translation result. |
| 8 | **Follow ChitroJera's ethics template** — disclose LLM use for synthesis, cite the ACL AI Assistance policy | ChitroJera Ethical Statement | We use Gemini for reference transcription and question drafting. Pre-empt reviewer objection. |
| 9 | **Use M3-VQA's three-setting protocol** if we later add retrieval | M3-VQA | Standard for separating model failure from evidence absence. |

---

## 4. What this changes about the plan

**Confirmed (B) is the right claim.** The four-format ablation is genuinely unclaimed in Bangla,
and two independent recent papers document that the surrounding literature is (a) translated from
English and (b) binary/WH rather than MCQ.

**The OCR experiment is now externally anchored**, not just a VMMU replication — IndicVisionBench
gives us a same-metric Bengali baseline on the same script, which is a far stronger position than
comparing only to VMMU's Vietnamese numbers.

**Two protocol changes before we resume:**
- add ANLS-W / ANLS-C to `ocr/metrics.py`;
- add a degeneracy counter to `ocr/run` scripts (empty or looping hypothesis is a distinct
  outcome from "read poorly", and dots.ocr proved the two are conflated otherwise).

**Still outstanding from the earlier audit, unchanged:**
- Tesseract has not been re-run over the 136 Integrated-MM renders, so the side-by-side table is
  not yet input-matched. This must happen before any number is quoted.
- reference verification stands at 26/136.
- the OCR subset's unit (questions vs figures) needs to be stated as a question-level sample.

---

## 5. Corpus inventory

```
papers/
  bangla-bayanno-2025.pdf.pdf        7pp    Bangla-Bayanno, 52.6K QA
  banglaverse-2026.pdf.pdf          34pp    BanglaVerse, 1,152 img
  bengali-llm-eval-2025.pdf.pdf     17pp    translated-benchmark LLM eval
  bengali-loop-2026.pdf.pdf          9pp    ASR/diarisation (Bangla infra, not VQA)
  chitrojera-2025.pdf.pdf           20pp    ChitroJera, ECML PKDD 2025
  indicvisionbench-2025.pdf.pdf     39pp    IndicVisionBench (OCR track)
  linguamark-2025.pdf.pdf            8pp    LinguaMark, 11 languages
  m3vqa-2026.pdf.pdf                37pp    M3-VQA, ACL 2026
  text/                                    extracted plain text
```

Note: the download skill's search returned BanglaVerse under two requested filenames
(`bengali-vqa-2025`, `bengali-vqa2-2022`); those duplicates were detected by byte size and
deleted. `bengali-vqa-2025.pdf.pdf` is in fact Bangla-Bayanno — the real *BengaliVQA* (Hasan
2025) is a Mendeley dataset (doi:10.17632/y9fw6k37n9.1), not on arXiv. Bengali VQA v1 /
Bengali CLEVR / Bengali VQA 2.0 are ICCIT/IEEE papers behind paywalls; their statistics are
available second-hand in ChitroJera Table 1, which is the authoritative summary used above.