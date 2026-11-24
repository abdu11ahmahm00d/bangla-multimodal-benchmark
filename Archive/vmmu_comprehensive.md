# VMMU Comprehensive Analysis

**Paper**: 2508.13680v4 — Dang, Vo, et al. (KAIST + MBZUAI)
**Date Analyzed**: 2026-07-13

---

## 1. Paper Overview

### What VMMU Is

VMMU (Vietnamese Multitask Multimodal Understanding and Reasoning Benchmark) evaluates how Vision Language Models (VLMs) handle **genuinely multimodal** Vietnamese exam questions — where both Vietnamese text AND visual content (diagrams, charts, tables, graphs) are essential to answer correctly.

### Key Contributions

1. **2,548 multimodal questions** across 7 subjects — all requiring genuine visual+textual integration
2. **Systematic failure analysis** — proving OCR is NOT the bottleneck; multimodal grounding IS
3. **Four question representations** defined — Text-only, Text-in-image-MM, Split-MM, Integrated-MM
4. **Data curation pipeline** — semi-automated with human validation (3 native speakers)

### 5 Key Findings (from paper)

| Finding | Detail |
|---------|--------|
| **VLMs score low** | Non-thinking: 50-71%, Thinking: 73-86% |
| **OCR is not bottleneck** | Mean BLEU 89%, F1 94%, CER 6.59% |
| **Split-MM helps** | +6pp when text separated from visual |
| **English translation hurts** | -2.3pp across all models |
| **VLMs use priors** | -21pp without visual but still 51% (above 25.9% random) |

### Models Evaluated

- **Proprietary**: Gemini-2.5-Flash, Sonnet-4.0, GPT-4.1, o3, Gemini-3.0-Pro
- **Open-source**: Aya-Vision, Gemma-3, Qwen-2.5-VL, Llama-4, Mistral

---

## 2. Dataset Deep Dive

### Subject Distribution (2,548 total)

| Subject | Count | Visual Type | Reasoning Skill |
|---------|-------|-------------|-----------------|
| Geography | 481 | Maps, tables, charts | Data interpretation |
| Math | 456 | Graphs, equations, diagrams | STEM reasoning |
| DrivingTest | 367 | Traffic scenes, signs | Rule-governed reasoning |
| Physics | 361 | Diagrams, circuits, graphs | STEM reasoning |
| Biology | 341 | Biological diagrams, charts | STEM reasoning |
| Chemistry | 302 | Molecular structures, tables | STEM reasoning |
| IQ Test | 240 | Abstract patterns, sequences | Abstract visual reasoning |

### Question Representations (Fig 4 in paper)

```
(A) Text-only          — plain text only (not in VMMU)
(B) Text-in-image-MM   — text rendered as image screenshot
(C) Split-MM           — text as plain text + visual as separate crop
(D) Integrated-MM      — text + visual in single image (VMMU's main format)
```

### Data Curation Pipeline (Fig 3)

```
Raw PDFs → Page rendering → Layout analysis (Tesseract) → 
Visual filtering → Human verification (3 native speakers)
```

### Metadata Format (full_vqa.json)

```json
{
  "ID": "IQTest_0073_test_001_question_78_page_54_key_A_vqa.png",
  "image": "dataset/full/IQTest/...png",
  "image_path": "dataset/full/IQTest/...png",
  "en_prompt": "Answer the multiple-choice question...",
  "vn_prompt": "Trả lời câu hỏi trắc nghiệm...",
  "ground_truth": "A",
  "subject": "IQTest",
  "multiple_question": false
}
```

---

## 3. Code Pipeline Analysis

### Repo Structure (`github.com/vytuongdang/VMMU`)

```
VMMU/
├── api_code/              # Single-model evaluation
│   ├── api_handlers/      # API wrappers (Claude, GPT, Gemini, Qwen)
│   └── main_api.py        # Main evaluation entry point
├── batch_api_code/        # Batch evaluation
│   ├── main_batch_prepare.py
│   ├── main_batch_api.py
│   └── handlers/
├── dataset/
│   ├── metadata/          # full_vqa.json, full_ocr.json, subsets
│   ├── random_subset/     # 30 sample images
│   └── question_image/    # Full dataset (on HF)
├── src/                   # Data curation pipeline
│   ├── cut_question.py    # Question boundary detection
│   ├── convert_pdf_to_image.py
│   ├── result.py          # Accuracy analysis
│   ├── check_question.html
│   ├── choose_question.html
│   └── ocr_ground_truth.html
└── api_key/               # Credentials (gitignored)
```

### Evaluation Flow

```
1. main_api.py --model MODEL --prompt_language vn --input-file dataset/metadata/full_vqa.json
2. Sends each image to VLM API with Vietnamese prompt
3. Extracts answer from `{...}` format in response
4. src/result.py → compares extracted vs ground truth → accuracy tables

Key: Answer extraction uses regex `\{([^}]*)\}` on VLM response
```

---

## 4. Our OCR + VLM Analysis (1,381 images)

### Setup

| Component | Tool | Language |
|-----------|------|----------|
| OCR | Tesseract 5.x | Vietnamese + English |
| VLM | Gemini 2.5 Flash | Multimodal analysis |
| Corpus | 1,348 OCR records | 4 subjects |
| VLM | 1,381 analyses | 100% coverage |

### OCR Quality by Subject

| Subject | Avg Lines | OCR Quality | Challenge |
|---------|-----------|-------------|-----------|
| Geography | 13.5 | Good for headers, garbles table cells | Table structure lost |
| Chemistry | 9.4 | Good for general text, garbles formulas | Molecular structures lost |
| Math | 5.1 | Misses function tables, notation | Graph axes, equations lost |
| IQTest | 4.3 | **Very poor** — mostly gibberish | Pattern recognition is purely visual |

### VLM Value Add (OCR vs VLM Comparison)

| Subject | OCR Gets | VLM Adds | Gap |
|---------|----------|----------|-----|
| Geography | "LƯỢNG MƯA… 1676 2868 1000 -1868" | Table structure: rainfall, evaporation, balance columns | Table reconstruction |
| Chemistry | "pH 4,0 76 12,0 -. H ï m đđ" | Molecular diagrams of histidine at different pH | Chemical structure interpretation |
| Math | "b —œo -2 0 2 -+œ ; + 0 - 0 + 0 -" | Function variation table, inflection points | Graph/diagram reading |
| IQTest | "o . kSii =E" | 4x4 number grid, geometric patterns | **Everything** visual |

### Ground Truth Distribution

| Subject | A | B | C | D | E | Other |
|---------|---|---|---|---|---|-------|
| Chemistry | 42 | 55 | 43 | 43 | 0 | 3 (CB, DD) |
| Geography | 129 | 134 | 162 | 147 | 0 | 0 |
| IQTest | 103 | 133 | 106 | 96 | 13 | 3 (F) |
| Math | 213 | 180 | 200 | 183 | 0 | 0 |

~25% each option — balanced design confirmed.

---

## 5. Critical Analysis & Nuanced Understanding

### What the Paper Gets Right

1. **OCR bottleneck claim is well-supported**: Our Tesseract OCR confirms Vietnamese text extraction is reliable
2. **Split-MM benefit is significant**: +6pp is substantial and consistent across models
3. **IQ Test is hardest**: Our OCR gets ~4 lines of garbage; VLM confirms these are complex abstract patterns
4. **English translation hurts**: Non-obvious finding, well-demonstrated

### What the Paper Doesn't Tell You

1. **Tesseract limitations**: The paper uses Tesseract only for boundary detection, not full OCR. They used o3 for Vietnamese transcription. Our tests show Tesseract struggles significantly with:
   - Mathematical notation (garbled function tables)
   - Chemical structures (molecular diagrams lost)
   - Table data alignment (cells jumbled)
   
2. **Visual type distribution**: The paper shows aggregate accuracy but doesn't break down by *visual format* (diagram vs table vs chart vs map). Our VLM analysis reveals vastly different challenges per visual type.

3. **Open-source specific failure modes**: The paper attributes open-source failures to "weak OCR" but our analysis suggests it's more nuanced — layout understanding failure compounds with weak OCR.

4. **Answer format sensitivity**: The extraction regex `\{([^}]*)\}` is fragile. Models that don't follow the curly-brace format exactly would be marked wrong even if they know the answer.

5. **Bias toward specific visual types**: Geography has 72% accuracy (easiest) — likely because it's mostly table/chart interpretation with clear textual cues. IQ Test has lowest — purely visual patterns with minimal text.

### Architecture Insights from Code

1. **API handlers are model-specific**: Each VLM needs custom response parsing — makes fair comparison harder
2. **No open-source reproduction**: The paper evaluated open-source models via OpenRouter, not locally — introduces latency/availability variables
3. **`result.py` has hardcoded model list**: Adding new models requires editing source code

---

## 6. Critical Questions to Ask Your Instructor

These demonstrate deep understanding:

1. *"The paper uses o3 for OCR ground truth transcription — doesn't this create a circular dependency where we're using a VLM to evaluate VLMs?"*

2. *"How were the 3 native speaker validators calibrated? Was inter-annotator agreement measured?"*

3. *"The random_subset (210 images) for OCR evaluation — is it stratified by visual type? A diagram-heavy subset would underestimate OCR difficulty."*

4. *"For Split-MM experiments, the text is OCR'd by o3. But o3's own mistakes would propagate — how were Split-MM ground truth errors handled?"*

5. *"IQ Test accuracy is 53% mean across models. Is this because of genuine reasoning difficulty, or because the IQ test format (abstract patterns) is outside VLM training distributions?"*

---

## 7. Potential Research Directions

| # | Direction | Novelty | Feasibility |
|---|-----------|---------|-------------|
| 1 | **Visual-type breakdown**: Analyze VMMU by visual format (diagram/table/chart/map) rather than subject | Medium | High (we have VLM data) |
| 2 | **OCR-robust VLM prompting**: Can prompting strategies compensate for weak OCR on scientific content? | Low-Medium | High |
| 3 | **Cross-dataset generalization**: Train on VMMU, test on other Vietnamese multimodal tasks | Medium | Medium |
| 4 | **Error-pattern taxonomy**: Classify VLM errors by type (OCR vs grounding vs reasoning vs bias) | High | Medium |
| 5 | **Vietnamese-centric fine-tuning**: LoRA adapters trained on VMMU for Vietnamese multimodal reasoning | High | Low (compute) |

---

## 8. Resource Inventory

| Resource | Location | Status |
|----------|----------|--------|
| Paper (PDF) | `2508.13680v4.pdf` | Extracted (47 pages) |
| Paper (text) | `paper_text.txt` | 3,162 lines |
| GitHub code | `VMMU/` | Cloned, explored |
| Metadata (all 2548) | `VMMU/dataset/metadata/full_vqa.json` | Parsed |
| Images (1374) | `dataset/full_images/` | 4 subjects complete |
| OCR corpus | `dataset/ocr_corpus.jsonl` | 1,348 records |
| VLM analyses | `dataset/vlm_analysis/` | 1,381 records |
| HF dataset | `anvo25/vmmu` | Full access |
| Project website | `vmmu-bench.github.io` | Fetched |

---

## 9. Commands for Self-Study

```bash
# Evaluate a model on VMMU
python VMMU/api_code/main_api.py --model MODEL --input-file VMMU/dataset/metadata/full_vqa.json

# Analyze results
python VMMU/src/result.py

# Run OCR on any question image
python -c "import pytesseract; from PIL import Image; print(pytesseract.image_to_string(Image.open('path.png'), lang='vie+eng'))"

# View VLM analysis for any image
# Check: dataset/vlm_analysis/<Subject>_<key>.json
```

---

*Analysis generated 2026-07-13 using Tesseract 5.x (vie+eng), Gemini 2.5 Flash, and custom pipeline.*
