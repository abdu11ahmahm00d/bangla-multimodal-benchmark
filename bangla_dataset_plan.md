# Bangla Multimodal Dataset — Data Collection Plan

**Date**: 2026-07-22
**Instructor Action Item**: Collect Bangla-language dataset from NCTB textbooks
**Long-Term Vision**: Intelligent Tutoring System for Class 9-10 Bangla students
**Methodology inspired by**: VMMU (Dang, Vo et al. 2025 — Vietnamese Multimodal Benchmark)

---

## 1. Why This Matters

VMMU proved that VLMs fail on low-resource language multimodal questions not because they can't read the text, but because they can't **connect** the text to the right visual evidence. Bangla is even more underserved — there is NO existing Bangla multimodal benchmark. A dataset of this kind would be the **first** of its kind, making it high-impact for publication.

**Publishing potential**: A Bangla multimodal question answering dataset from NCTB textbooks, with diagnostic evaluation of VLMs, would be competitive at ACL, EMNLP, NAACL, or COLING — following VMMU's model.

---

## 2. Source Material — NCTB Class 9-10 Textbooks

### Available at: nctb.gov.bd (free PDFs)

### Target Subjects (start with STEM + high-diagram subjects):

| Priority | Subject (Bangla) | Subject (English) | Why Multimodal |
|----------|-------------------|-------------------|----------------|
| **P1** | পদার্থবিজ্ঞান | Physics | Diagrams, circuits, graphs |
| **P1** | রসায়ন | Chemistry | Molecular structures, tables |
| **P1** | জীববিজ্ঞান | Biology | Cell diagrams, charts, taxonomy |
| **P1** | গণিত | Mathematics | Graphs, geometry, coordinate planes |
| **P1** | উচ্চতর গণিত | Higher Mathematics | Complex graphs, functions |
| **P2** | বিজ্ঞান | General Science | Mixed diagrams, charts |
| **P2** | ভূগোল ও পরিবেশ | Geography & Environment | Maps, climate data tables |
| **P2** | তথ্য ও যোগাযোগ প্রযুক্তি | ICT | Diagrams, flowcharts |
| **P3** | অর্থনীতি | Economics | Graphs, data tables |
| **P3** | কৃষিশিক্ষা | Agriculture Studies | Diagrams, charts |
| **P3** | অন্যান্য | Others (as capacity allows) | |

**Phase 1**: 6 P1 subjects. **Phase 2**: 3 P2 subjects. **Phase 3**: remaining.

### English Version Available Too
All NCTB books come in both Bangla and English versions. We start with **Bangla** (higher publication value, addresses true low-resource gap), but having English versions enables cross-lingual experiments (like VMMU's English translation analysis).

---

## 3. The Pipeline (from VMMU, adapted for Bangla)

```
Raw PDFs (NCTB Class 9-10)
    │
    ▼
[Stage 1] PDF → Page Images (png, 300 DPI)
    │
    ▼
[Stage 2] Layout Analysis — detect question boundaries using Tesseract + Bangla OCR
          Detect "প্রশ্ন" (question) markers, image regions
    │
    ▼
[Stage 3] Modality Classification — separate multimodal vs text-only questions
          Visual filter: detect diagrams, tables, graphs, charts
    │
    ▼
[Stage 4] Human Verification — 3 Bangla-speaking annotators verify:
          ✓ Question boundaries correct
          ✓ Modality label correct (multimodal vs text-only)
          ✓ Answer key is accurate
    │
    ▼
[Stage 5] Metadata & Formatting — package into structured JSON
    │
    ▼
[Stage 6] VLM Evaluation — run baseline evaluations on collected data
```

### Stage 1: PDF Acquisition & Rendering

- Download PDFs from NCTB official site (free, legal for non-commercial research)
- Render each page to PNG at 300 DPI using pymupdf
- Expected output: ~200-400 pages per subject × 6 P1 subjects = ~1,800-2,400 page images

### Stage 2: Layout Analysis

Adapted from VMMU's approach (paper §3.3):

1. **Tesseract OCR with Bengali (`ben`)**: Detect text regions and identify question markers
   - Bangla question marker: "প্রশ্ন" (Prashna)
   - Also detect: "চিত্র" (figure), "সারণি" (table), "গ্রাফ" (graph), "ছক" (chart)
   
2. **Question boundary detection**: Split page images into individual question regions
   - Based on "প্রশ্ন ১", "প্রশ্ন ২"... numbering patterns
   - Similar to VMMU's "Câu" (Câu) detection for Vietnamese

3. **Image region detection**: Contour analysis to find non-text visual regions
   - Diagrams, graphs, tables embedded in questions
   - Geometric filtering to distinguish decorative elements from meaningful visuals

### Stage 3: Modality Classification

Automated filter to classify each extracted question:

| Label | Description | Example |
|-------|-------------|---------|
| **Multimodal** | Question REQUIRES both text + image | "চিত্রটি দেখে উত্তর দাও" (Look at the figure and answer) |
| **Text-only** | Image is decorative or redundant | Pure text question, no visual needed |
| **Table** | Question centers on a data table | "সারণি থেকে তথ্য নিয়ে..." (From the table...) |
| **Diagram** | Question requires diagram interpretation | Circuit diagram, molecular structure, graph |

**Key innovation over VMMU**: We add visual-type sub-labels (Table/Diagram/Graph/Map/Chart) from the start. VMMU only grouped by subject. This enables finer-grained diagnostic analysis.

### Stage 4: Human Verification (Critical for Quality)

**Team**: Minimum 3 Bangla-native speakers (ideally university students familiar with NCTB curriculum)

**Task for each annotator**:
1. Verify question boundary is correct
2. Verify modality label (multimodal vs text-only)
3. Verify/correct the answer key
4. Mark any images with quality issues (blurry, truncated, wrong crop)

**Quality metrics**:
- **Inter-annotator agreement**: Cohen's Kappa ≥ 0.8
- **Disagreements resolved by majority vote**
- **10% of data double-annotated** for ongoing quality monitoring

**Time estimate**: ~2-3 minutes per question × 3 annotators

### Stage 5: Metadata Format

```json
{
  "id": "PHY_001",
  "subject": "পদার্থবিজ্ঞান",
  "subject_en": "Physics",
  "class": "9-10",
  "chapter": "পদার্থের অবস্থা",
  "chapter_en": "States of Matter",
  "source_pdf": "physics_class_9_10.pdf",
  "source_page": 42,
  "question_text": "চিত্রটি দেখে বলো, কোন প্রক্রিয়ায় কঠিন পদার্থ সরাসরি বাষ্পে পরিণত হয়?",
  "options": {
    "A": "গলন",
    "B": "বাষ্পীভবন",
    "C": "ঊর্ধ্বপাতন",
    "D": "ঘনীভবন"
  },
  "ground_truth": "C",
  "modality": "multimodal",
  "visual_type": "diagram",
  "visual_description": "Phases of matter transition diagram showing solid/liquid/gas with arrows",
  "has_multiple_questions": false,
  "image_path": "images/PHY_001.png",
  "ocr_text": "… (Bangla OCR output)",
  "annotator_verified": true,
  "annotator_id": "ann_03",
  "notes": ""
}
```

---

## 4. People Needed & Roles

| Role | # Needed | Qualifications | Time Commitment |
|------|----------|---------------|-----------------|
| **Project Lead** (you) | 1 | Technical oversight, pipeline setup, VLM eval | Full |
| **Annotator** | 3+ | Bangla native, Class 9-10 science background | ~10-15 hrs/week |
| **Validator** | 1 | Same as annotator + resolving disagreements | ~5 hrs/week |
| **Technical Assistant** | 0-1 | Python, OCR pipeline help if needed | As needed |

### Recruitment Plan
- University classmates (Bangla-speaking, science background)
- Pay: competitive with local hourly rate or co-author credit on publication
- Training: 1-2 hour session on annotation guidelines, then 10 test questions

---

## 5. Timeline (Starting Now → July 18)

| Phase | Task | Dates | Who |
|-------|------|-------|-----|
| **0** | Download all P1 NCTB PDFs | Day 1 | You |
| **0** | Install Bengali Tesseract + test OCR | Day 1 | You |
| **1** | Render PDFs → page images | Day 1-2 | You (automated) |
| **1** | Write question boundary detection script | Day 2-3 | You |
| **2** | Recruit 3+ annotators | Day 2-4 | You |
| **2** | Write annotation guidelines + training set | Day 3-4 | You |
| **3** | Run automated extraction pipeline | Day 3-5 | You |
| **3** | First batch annotation (100 questions) | Day 4-6 | Annotators |
| **4** | Quality check, fix pipeline issues | Day 5-7 | You + Validator |
| **4** | Full annotation run | Day 6-12 | Annotators |
| **5** | Package dataset, calculate stats | Day 12-14 | You |
| **5** | Run baseline VLM evaluation | Day 13-15 | You |
| **6** | **Draft deadline — submit to instructor** | **Day 16-18** | You |

**First 5 days are heaviest for you** — PDF processing, pipeline setup, annotator training. After that, annotators carry the bulk of the work while you monitor quality.

---

## 6. Estimated Dataset Size

| Subject | Est. Pages | Est. Questions | Est. Multimodal Qs |
|---------|-----------|----------------|---------------------|
| Physics | ~366 | ~400-500 | ~250-350 |
| Chemistry | ~310 | ~350-450 | ~200-300 |
| Biology | ~326 | ~350-450 | ~250-350 |
| Mathematics | ~389 | ~450-550 | ~200-300 |
| Higher Math | ~342 | ~350-450 | ~150-250 |
| Science (General) | ~254 | ~300-400 | ~150-250 |
| **Total P1** | **~1,987** | **~2,200-2,800** | **~1,200-1,800** |

**Target minimum**: 1,000 multimodal questions (comparable to VMMU's scale of 2,548)

---

## 7. Technical Requirements

### OCR
- **Tesseract**: Bengali language pack available (`ben` + `beng` script)
- Download: `https://github.com/tesseract-ocr/tessdata/raw/main/ben.traineddata`
- Install to: tessdata directory (same as Vietnamese was installed)

### PDF Processing
```python
import pymupdf
doc = pymupdf.open("physics.pdf")
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=300)
    pix.save(f"pages/physics_page_{i+1:03d}.png")
```

### VLM Evaluation (later phase)
Use Gemini 2.5 Flash (same keys we already have) + OpenRouter as backup
Prompts in Bangla + English for cross-lingual analysis

---

## 8. Publication Angle

Following VMMU's structure, the paper would cover:

1. **First Bangla multimodal benchmark** — novelty claim
2. **Dataset statistics** — subject distribution, visual types, question formats
3. **VLM evaluation** — 5+ models on Integrated-MM, Split-MM
4. **OCR analysis** — Is Bangla OCR a bottleneck? (probably yes, Bangla has complex conjuncts)
5. **Language analysis** — Bangla vs English prompting
6. **Error diagnosis** — What types of errors dominate?

### Target venues (ranked):
- **ACL Rolling Review** → ACL/EMNLP (NLP + multilingual)
- **COLING** (multilingual focus)
- **ICLR** (if including training/fine-tuning experiments)
- **NeurIPS Datasets & Benchmarks** (if large enough scale)

---

## 9. Immediate Next Steps (This Week)

1. Download P1 NCTB PDFs from nctb.gov.bd
2. Install `ben.traineddata` for Tesseract
3. Render first textbook (Physics) to pages
4. Run layout analysis — see how well "প্রশ্ন" detection works
5. Extract 20 sample questions manually to test the pipeline
6. Recruit annotators

---

*Plan built on methodology from VMMU (Dang, Vo, Villa-Cueva et al., arXiv:2508.13680) and the Blind-Agent Vision Pipeline (.opencode/skills/vision-pipeline/)*
