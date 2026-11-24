# Bangla Multimodal Dataset — Full Pipeline Reference

## 1. Overview

This pipeline creates a Bangla multimodal MCQ dataset from NCTB Class 9-10 textbooks. It is inspired by VMMU (Dang, Vo et al., arXiv:2508.13680) and adapted for:
- Bangla language (Bengali script)
- Textbook content (not exam papers)
- Novice-friendly XLSX-based data collection
- VLM-assisted question generation

**Stack**: Python 3.11, Tesseract 5.x (vie+ben), Gemini 2.5 Flash API, pymupdf, openpyxl, gdown

---

## 2. Vision Pipeline (Blind-Agent Protocol)

Located at: `.opencode/skills/vision-pipeline/SKILL.md`

### 2.1 Tesseract Configuration

```python
import pytesseract
import os

# Path (Windows default)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Language packs directory (user-writable alternative to Program Files)
os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')

# Available languages installed:
#   'ben' — Bengali (normal)
#   'vie' — Vietnamese
#   'eng' — English (always default)
#   'beng' — Bengali script variant (if available)
```

**Install a new language**:
```powershell
Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata/raw/main/{lang}.traineddata" -OutFile "$env:USERPROFILE\.opencode\tessdata\{lang}.traineddata"
```

### 2.2 Gemini VLM API

```python
from google import genai

GEMINI_KEY = '`REDACTED — see ~/.config/opencode/keys.md`'   # from keys.md
client = genai.Client(api_key=GEMINI_KEY)

# Call pattern for images:
with open(image_path, 'rb') as f:
    img_data = f.read()
response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents=['Your prompt here', genai.types.Part.from_bytes(data=img_data, mime_type='image/png')]
)
vlm_text = response.text
```

**Fallback**: OpenRouter API (key in keys.md) gives access to qwen2.5-vl-72b and other models when Gemini is rate-limited.

### 2.3 When to Use What

| Task | Tool | Why |
|------|------|-----|
| Extract raw Bangla/Vietnamese text | Tesseract lang='ben' or 'vie' | Fast, local, no API cost |
| Understand diagrams/graphs/tables | Gemini VLM | OCR destroys visual structure |
| High-quality bilingual translation | Gemini VLM | Context-aware |
| Layout detection | Tesseract (boundaries only) | Cheap, good enough for "প্রশ্ন" or "Câu" detection |
| Full-page content extraction | Gemini VLM | Better than OCR for mixed text+image |

---

## 3. NCTB Textbook Download Pipeline

### 3.1 Find Download Links

NCTB textbooks are freely available at:
- `https://nctbbooks.com/categories/class-nine-ten/` (mirror, fast Google Drive links)
- `https://nctb.gov.bd/` (official, slower)

All 33 subjects available in Bangla + English versions. Physics (~105MB), Chemistry (~99MB), Biology (~107MB).

### 3.2 Download Script

```python
import gdown

urls = {
    'Physics': 'https://drive.google.com/uc?export=download&id=121GCSD2909n-ETowJfdtzqOoVcdAe9Fx',
    'Chemistry': 'https://drive.google.com/uc?export=download&id=1m2QJVWBp1da99iU6GH-u0IldYflZuCFR',
    'Biology': 'https://drive.google.com/uc?export=download&id=1cbxXBB1uU4c7Q2rA54fpbmxVFSUKtZDA',
}

for subject, url in urls.items():
    gdown.download(url, f'nctb_bangla/{subject}_9_10_bn.pdf', quiet=False)
```

### 3.3 Render Pages to Images

```python
import pymupdf

doc = pymupdf.open('Physics_9_10_bn.pdf')
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=300)
    pix.save(f'pages/Physics_page_{i+1:03d}.png')
```

Sampling strategy: render pages at intervals (e.g., pages at 1/6, 2/6, 3/6, 4/6, 5/6 of total pages) to capture a spread of content types.

---

## 4. MCQ Generation Pipeline (VLM-Powered)

### 4.1 Page Scanning for Multimodal Potential

Use Gemini to score each page for MCQ viability:

```python
response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents=[
        'This is a page from a Bangladeshi NCTB Class 9-10 textbook in Bangla. '
        'Analyze it for MULTIMODAL MCQ POTENTIAL (0-10): can a multiple-choice question '
        'be created from this page that requires BOTH the Bangla text AND a diagram/visual to answer?\n\n'
        'Return JSON only:\n'
        '{"score": 0-10, "has_diagram": bool, "diagram_type": "diagram/table/graph/formula/map/none", '
        '"reason": "one sentence why", "possible_question_topic": "brief topic"}',
        genai.types.Part.from_bytes(data=img_data, mime_type='image/png'),
    ]
)
```

Pick top-scoring pages (score >= 9) across different subjects and visual types.

### 4.2 MCQ Question Generation

For each selected page:

```python
response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents=[
        'You are creating a Bangla multimodal MCQ from this NCTB Class 9-10 textbook page. '
        'The question must require BOTH the Bangla text AND the visual (diagram/table) to answer.\n\n'
        'Return JSON ONLY:\n'
        '{\n'
        '  "id": "Subject_001",\n'
        '  "subject": "SubjectName",\n'
        '  "class": "9-10",\n'
        '  "source": "NCTB Subject Class 9-10",\n'
        '  "visual_type": "diagram/table/etc",\n'
        '  "question": {"bn": "question in Bangla (exact, from the page)"},\n'
        '  "options": {\n'
        '    "A": "option A",\n'
        '    "B": "option B",\n'
        '    "C": "option C",\n'
        '    "D": "option D"\n'
        '  },\n'
        '  "ground_truth": "correct letter",\n'
        '  "description": {\n'
        '    "bn": "Explain why each option is right/wrong in Bangla. Format: A is wrong because... B is correct because..."\n'
        '  }\n'
        '}',
        genai.types.Part.from_bytes(data=img_data, mime_type='image/png'),
    ]
)
```

### 4.3 Quality Checks

- Verify ground_truth is one of A/B/C/D
- Verify description covers ALL 4 options (not just the correct one)
- Verify question requires the image to answer (not text-only solvable)
- Verify options are distinct and non-overlapping

---

## 5. Data Schema (Canonical JSON)

### 5.1 Final Merged Format (full_merged.json)

```json
{
  "id": "Bangla_0001",
  "subject": "Chemistry",
  "class": "9-10",
  "source": "NCTB Chemistry Class 9-10 (Bangla)",
  "source_file": "abdullah.xlsx",
  "image": "images/Bangla_0001.png",
  "visual_type": "diagram",
  "question": {
    "bn": "বাংলা প্রশ্ন..."
  },
  "options": {
    "A": "বিকল্প A",
    "B": "বিকল্প B",
    "C": "বিকল্প C",
    "D": "বিকল্প D"
  },
  "ground_truth": "C",
  "description": {
    "bn": "A ভুল কারণ... B সঠিক কারণ..."
  }
}
```

### 5.2 XLSX Column Mapping (for novices)

| XLSX Column | JSON Field | Notes |
|-------------|-----------|-------|
| id | (ignored) | Auto-assigned during merge |
| subject | subject | Physics, Chemistry, Biology, Math, etc. |
| visual_type | visual_type | diagram/table/graph/formula/map/circuit (or custom) |
| question | question.bn | Full Bangla question text |
| option_a | options.A | Full option text in Bangla |
| option_b | options.B | Full option text in Bangla |
| option_c | options.C | Full option text in Bangla |
| option_d | options.D | Full option text in Bangla |
| ground_truth | ground_truth | A, B, C, or D |
| description | description.bn | Bangla explanation of all 4 options |
| image_file | (used to copy image) | Filename; image renamed to Bangla_NNNN.png in output |

### 5.3 Visual Type Taxonomy

| Value | Description |
|-------|-------------|
| diagram | Process diagrams, scientific illustrations, labeled drawings |
| table | Data tables, periodic tables, comparison charts |
| graph | Line graphs, bar charts, pie charts |
| formula | Chemical formulas, mathematical equations |
| map | Geographical maps, locations |
| circuit | Circuit/electrical diagrams |
| (custom) | Anything not covered above — never leave blank |

---

## 6. Novice Pipeline (submissions/)

### 6.1 Directory Structure

```
submissions/
├── abdullah/                          ← Reference example
│   ├── abdullah.xlsx                  ← 3 sample rows filled
│   └── images/
│       ├── Chemistry_page_207.png
│       ├── Biology_page_109.png
│       └── Physics_page_245.png
├── abdullah_template.xlsx             ← Blank template (novices copy this)
├── README.md                          ← Instructions (English + Bangla)
```

### 6.2 Novice Workflow

1. Create folder named after themselves inside `submissions/`
2. Copy `abdullah_template.xlsx` into their folder, rename to `theirname_questions.xlsx`
3. Create `images/` subfolder inside their folder
4. Open XLSX, delete rows 2-4 (sample data), keep headers
5. Fill each row: question, options A-D, ground_truth, description, visual_type, image_file
6. Save images to `images/` folder — name files with page numbers (e.g., `physics_p42.png`)
7. Submit the entire `theirname/` folder

### 6.3 Merge Script (we run)

```bash
python merge_submissions.py
```

Scans `submissions/` for contributor folders → reads XLSX + images → assigns global IDs → renames images → outputs `output/full_merged.json` + `output/images/`.

---

## 7. Folder Structure (Complete Workspace)

```
nctb_bangla/
├── abdullah_template/                 ← Abdullah's template
│   ├── images/
│   │   ├── Chemistry_page_207.png
│   │   ├── Biology_page_109.png
│   │   └── Physics_page_245.png
│   └── abdullah_template.json
├── novice_pipeline/                   ← The production pipeline
│   ├── submissions/                   ← Give this to novices
│   │   ├── abdullah/                  ← Reference example
│   │   │   ├── abdullah.xlsx
│   │   │   └── images/
│   │   ├── abdullah_template.xlsx     ← Clean template
│   │   └── README.md                  ← Instructions
│   ├── output/                        ← Auto-generated by merge script
│   │   ├── full_merged.json
│   │   └── images/
│   └── template/
│       └── abdullah_template.xlsx
├── pages/                             ← Rendered textbook pages (intermediate)
├── samples/                           ← High-res rendered pages for scanning
├── Physics_9_10_bn.pdf                ← Downloaded textbooks
├── Chemistry_9_10_bn.pdf
├── Biology_9_10_bn.pdf
├── merge_submissions.py               ← Merge script (root for easy access)
├── scan_pages.py                      ← VLM page scanner
├── create_samples.py                  ← MCQ generator
├── create_template_xlsx.py            ← XLSX template builder
├── populate_submission.py             ← Test data populator
└── future_english_injection.md        ← Batch translation reference
```

---

## 8. Key Commands Reference

### Download textbooks
```bash
python -m gdown "GOOGLE_DRIVE_URL" -O "Physics_9_10_bn.pdf"
```

### Render pages
```python
page = doc[page_idx]
pix = page.get_pixmap(dpi=200)   # 200 for scanning, 300 for final
pix.save("page.png")
```

### Scan pages for MCQ potential
```bash
python scan_pages.py
```

### Generate MCQ samples
```bash
python create_samples.py
```

### Build XLSX template
```bash
python create_template_xlsx.py
```

### Merge submissions
```bash
python merge_submissions.py
```

### Run OCR on an image
```python
pytesseract.image_to_string(Image.open("img.png"), lang='ben')
```

### Call Gemini VLM
```python
client.models.generate_content(model='gemini-2.5-flash', contents=[prompt, ImagePart])
```

---

## 9. Configuration

### Tesseract
- **Binary path**: `C:\Program Files\Tesseract-OCR\tesseract.exe`
- **Language packs dir**: `~/.opencode/tessdata/` (or `Program Files/Tesseract-OCR/tessdata/`)
- **Currently installed**: `eng`, `vie`, `ben`
- **Install new**: download `.traineddata` from GitHub tesseract-ocr/tessdata

### Gemini
- **Key** (from keys.md): ``REDACTED — see ~/.config/opencode/keys.md``
- **Model**: `gemini-2.5-flash` (fast, strong vision, free tier)
- **Key format**: `AQ.` prefix (Google AI Studio key)

### Python Dependencies
```
pytesseract, Pillow, google-genai, pymupdf, openpyxl, gdown, requests
```

---

## 10. Publication Strategy

Following VMMU's paper structure:

1. **Introduction** — No Bangla multimodal benchmark exists
2. **Related Work** — MMMU, VMMU, CMMMU, JMMMU (all language-specific, none for Bangla)
3. **Dataset** — NCTB Class 9-10, 6 STEM subjects, visual type taxonomy
4. **Curation Pipeline** — PDF → detection → OCR → VLM filtering → human verification
5. **Evaluation** — 5+ VLMs on Bangla multimodal questions (Integrated-MM vs Split-MM)
6. **OCR Analysis** — Bengali conjunct character challenges, Tesseract vs VLM transcription
7. **Error Diagnosis** — Error types by visual format
8. **Conclusion** — Impact, limitations, future work

**Target venues**: ACL Rolling Review → ACL/EMNLP, COLING, NeurIPS Datasets & Benchmarks

---

## 11. Key Findings Reference (from VMMU analysis)

| Finding | Detail |
|---------|--------|
| OCR is not the bottleneck | o3 achieves BLEU 89%, F1 94% on Vietnamese — BUT this uses VLM-level OCR, not Tesseract |
| English translation hurts | -2.3pp across all models — language-native evaluation is essential |
| Split-MM helps | +6pp when text separated from image |
| Thinking models dominate | 73-86% vs 50-71% for non-thinking |
| IQ Test is hardest | Purely visual, OCR produces gibberish |
| Open-source gap | 35% vs 68% — weak embedded OCR is primary cause |
| VLMs guess without seeing | Remove visual → still 51% (above 25.9% random) |

---

## 12. Memory Reference

This pipeline is saved in agentmemory as:
- `pattern/blind-agent-vision-pipeline-protocol` — Vision pipeline protocol
- `decision/bangla-nctb-dataset-collection-plan-drafted` — Collection plan
- `config: skill-registry` — Vision-pipeline skill registration
- `learning/vmmu-paper-uses-two-different-ocr-methods` — Key VMMU insight

Skill file: `.opencode/skills/vision-pipeline/SKILL.md`

---

## 13. Bangla Font Rendering (CRITICAL)

### The Problem
PIL's `ImageFont` and matplotlib **cannot** render Bengali text correctly. Both lack HarfBuzz-based OpenType shaping, so:
- Conjunct ligatures (যুক্তাক্ষর like ক+ষ+ণ=ক্ষ্ণ) render as separate broken characters
- Vowel signs (কার) don't attach to correct consonants
- Output looks like "garbled/tofu" text

### The Fix: Playwright (Chromium) Rendering
Chromium has **HarfBuzz** built in, which handles Bengali script shaping properly.

```python
from playwright.sync_api import sync_playwright

# 1. Embed the Bangla font via @font-face
# 2. Render text + image in HTML
# 3. Take screenshot with page.screenshot(full_page=True)
```

**Script**: `generate_formats_final.py` in project root.

### Font Selection
| Font | Coverage | Works With |
|------|----------|-----------|
| NotoSansBengali-Regular.ttf (200KB) | Bengali ONLY | ❌ Missing Latin glyphs (A/B/C/D, numbers) |
| NotoSans-Regular.ttf (569KB) | Bengali + Latin + everything | ✅ Full coverage |

**Never use Bengali-only font** — always use full NotoSans (or similar dual-coverage font).

### Installation
```python
# Already downloaded to:
FONT_PATH = r'C:\Users\YourName\Documents\3rd_paper\fonts\NotoSans-Regular.ttf'
```

### Do NOT
- Use PIL `ImageFont.truetype()` — no OpenType shaping
- Use matplotlib `fig.text(fontproperties=...)` — no OpenType shaping  
- Use Bengali-only font file (missing Latin glyphs for option labels)

### DO
- Use Playwright (Chromium) with HTML+CSS rendering
- Embed font via `@font-face` in HTML
- Take full-page screenshot

---

## 14. Four Question Formats — Generation

VMMU uses 4 formats for diagnostic experiments. Our Split-MM collection format is the starting point.

### Format Reference

| Format | Description | How It's Used | Generated From Split-MM? |
|--------|-------------|--------------|-------------------------|
| **A. Text-only** | Question text only, no image | Bias/semantic priors check | ✅ Trivial — just drop `image` field |
| **B. Text-in-image-MM** | Text rendered on white canvas, image below | Baseline for text-reading difficulty | ✅ `generate_formats_final.py` generates this |
| **C. Split-MM** (our collection format) | Text in JSON, image as separate file | Diagnostic: measuring layout interference | ✅ Already collected |
| **D. Integrated-MM** (VMMU's core setting) | Question text overlaid ON TOP of visual image | VMMU's main evaluation format | ✅ `generate_formats_final.py` generates this |

### Generation Script

**File**: `generate_formats_final.py` in project root.

**How it works**:
1. Reads `full_merged.json` (Split-MM)
2. For each question, generates:
   - `{id}_integrated.png` — Integrated-MM (text overlaid on image)
   - `{id}_textinimage.png` — Text-in-image-MM (text on white canvas + image below)
   - `{id}_textonly.txt` — Text-only (just question + options + answer)
3. Uses Playwright (Chromium) to render HTML → screenshot → proper Bengali shaping
4. Output goes to `formats_final/` folder

**Batch command**:
```bash
python generate_formats_final.py
```

Takes ~10 seconds per 100 questions. For 2000 questions, allow ~3-4 minutes.

### Rendering Pipeline Details

```
Split-MM JSON → Jinja2-style HTML template → 
    @font-face loads NotoSans-Regular.ttf →
    Chromium renders (HarfBuzz shapes Bengali) →
    page.screenshot(full_page=True) →
    PNG saved to output folder
```

### Important
- Integrated-MM = VMMU's "core setting" — all accuracy numbers in paper use this format
- Split-MM is only a **diagnostic tool** (measuring +6pp gap from Separating text)
- You MUST generate Integrated-MM from Split-MM before running evaluation
- Adding the `description` field to the JSON is our innovation — VMMU doesn't have this

---

## 15. VMMU OCR Methodology Reference

VMMU used **three separate OCR approaches** at different pipeline stages:

### 1. Tesseract — Layout Analysis Only (Not Content)
- **Purpose**: Detect WHERE questions start on a page, NOT what the text says
- **Method**: Tesseract + regex for Vietnamese markers like `Câu\s?\d+`
- **Output**: Bounding boxes + line-level text regions
- **Combined with**: Contour analysis, geometric filtering, morphological operations
- **Multi-page handling**: `cv2.vconcat` to stitch split questions

### 2. o3 VLM — Ground Truth Transcription
- **Purpose**: Perfect transcription of ALL embedded text
- **Method**: Ask o3 to transcribe into JSON (`"Text"`, `"Image description"`)
- **Human verification**: Native Vietnamese speaker verifies + corrects
- **Size**: 210-question subset
- **Used to measure**: BLEU/F1/CER/WER of other VLMs against this ground truth

### 3. Four Question Representations — Different OCR Demands

| Format | VLM Must OCR | OCR Difficulty |
|--------|-------------|---------------|
| Text-only | Nothing | None |
| Text-in-image-MM | Everything from screenshot | Hard |
| Split-MM | Only visual evidence (diagram labels) | Easy |
| Integrated-MM | Text + visual interleaved | Hardest |

### Key OCR Findings
- **Proprietary VLMs**: Mean F1 94.30% → "OCR is not bottleneck"
- **Open-source VLMs**: Best F1 82%, worst F1 0.23% → "Failure driven by weak embedded OCR"
- **Split-MM vs Integrated-MM**: +6pp gain when text is separated — layout interference is real
- **Our approach**: We use Gemini 2.5 Flash for OCR (parallel to VMMU's o3 usage), NOT Tesseract

---

## 16. VMMU Accuracy Reference (for comparison)

| Model | Accuracy (Integrated-MM) | Best Subject | Worst Subject |
|-------|-------------------------|-------------|--------------|
| o3 (OpenAI) | ~86% | — | — |
| Gemini 3.0 Pro | ~80% | — | — |
| GPT-4.1 | ~73% | — | — |
| Gemini 2.5 Flash | ~64% | — | — |
| Sonnet 4.0 | ~71% | — | — |
| Best open-source (Qwen-2.5-VL-72B) | ~58% | — | — |
| **VMMU mean** | **~66%** | — | — |
| Open-source mean | **~35%** | — | — |

## 17. Data Schema

### JSON Structure (per entry)
```json
{
  "id": "Bangla_0001",
  "image": "images/Bangla_0001.png",
  "question": {
    "bn": "বাংলা প্রশ্ন...",
    "en": null
  },
  "options": {
    "A": "অপশন A",
    "B": "অপশন B",
    "C": "অপশন C",
    "D": "অপশন D"
  },
  "ground_truth": "C",
  "description": {
    "bn": "ব্যাখ্যা...",
    "en": null
  },
  "subject": "পদার্থবিজ্ঞান",
  "visual_type": "diagram",
  "source_page": 42,
  "contributor": "abdullah"
}
```

### XLSX Column Mapping (for novice contributors)

| Column | Type | Example |
|--------|------|---------|
| `question` | text (Bangla) | চিত্রটি দেখে বলো, প্রতিফলন কোণের মান কত? |
| `option_a` | text (Bangla) | 60° |
| `option_b` | text (Bangla) | 90° |
| `option_c` | text (Bangla) | 30° |
| `option_d` | text (Bangla) | 120° |
| `ground_truth` | single letter (A/B/C/D) | C |
| `description` | text (Bangla) | A ভুল কারণ... B সঠিক কারণ... |
| `image_file` | filename | physics_p42.png |
| `visual_type` | one of 6 types | diagram |

### Visual Type Taxonomy
| Tag | Use Case |
|-----|----------|
| `diagram` | Process diagrams, scientific illustrations, labeled drawings |
| `table` | Data tables, periodic tables, comparison charts |
| `graph` | Line graphs, bar charts, pie charts |
| `formula` | Chemical formulas, mathematical equations |
| `map` | Geographical maps, locations |
| `circuit` | Circuit/electrical diagrams |

If the visual doesn't fit any category, write a descriptive term (e.g., `photo`, `flowchart`). Never leave blank.

### Image Naming Convention
```
{SourceSubject}_p{PageNumber}.png
Example: physics_p42.png, chemistry_p207.png
```
