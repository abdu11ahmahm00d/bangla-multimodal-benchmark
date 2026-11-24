# VMMU OCR Methodology — Complete Reference

## Three Separate OCR Approaches

VMMU used different OCR strategies at different stages of the pipeline. They are NOT interchangeable — each serves a specific purpose.

---

## 1. Tesseract OCR — Layout Analysis Only (No Content Reading)

**Paper ref**: Section D.5, "Question boundary detection and extraction"

| Aspect | Detail |
|--------|--------|
| **Purpose** | Detect WHERE questions start on a page — NOT what the text says |
| **Tool** | Tesseract OCR (Smith, 2007) |
| **What it produces** | Bounding boxes + line-level text regions |
| **Detection method** | Regex for Vietnamese markers: `Câu\s?\d+[:.]` ("Câu" = Question) |
| **Group detection** | Also detects group directives like `Dùng dữ kiện cho câu 1–5` ("Use given data for Questions 1–5") to preserve shared context |
| **Multi-page handling** | If question spans 2 pages → stitch fragments vertically via `cv2.vconcat` |
| **Combined with** | (1) Contour-area analysis for non-text shapes, (2) Geometric filtering by aspect ratio/size, (3) Morphological operations for complex visual structures |
| **Human verification** | Three Vietnamese native speakers (co-authors) triple-verify all crops, modality labels, and answers |

**Key takeaway**: Tesseract was used for layout detection, NOT for reading the actual Vietnamese content. It finds "Câu 5" on a page but doesn't need to understand the Chemistry question itself.

---

## 2. o3 VLM OCR — Ground Truth Transcription

**Paper ref**: Section 4.1, "OCR is not the bottleneck"

| Aspect | Detail |
|--------|--------|
| **Purpose** | Create perfect ground-truth transcriptions to evaluate other VLMs' OCR quality |
| **Tool** | o3 (OpenAI) + human verification |
| **How** | Ask o3 to transcribe ALL embedded text into JSON format |
| **Human step** | Native Vietnamese speaker verifies and corrects o3's output |
| **Sample size** | 210 questions (subset of 2,548) |
| **Prompt** | Two versions — English and Vietnamese |
| **Output format** | `{"Text": "extract textual content, exclude figures/tables", "Image description": "describe figures/tables in Vietnamese or leave blank"}` |
| **Used to measure** | BLEU ↑, F1 ↑, CER ↓, WER ↓ of other VLMs against this ground truth |

**Prompt used** (English):
```
Perform OCR on the image and return the result in this JSON format:
{
  "Text": "Extract only the textual content, excluding figures and tables.
           Use Unicode math symbols (e.g. √, π) and '/' for fractions (e.g. 1/5).",
  "Image description": "If figures or tables are present, describe them in
                        Vietnamese; otherwise, leave blank."
}
```

**Key takeaway**: o3 + human = the gold standard. This is what produced their claim "OCR is not the bottleneck."

---

## 3. The Accuracy Table (Table 2)

| Model | BLEU ↑ | F1 ↑ | CER ↓ | WER ↓ |
|-------|--------|------|-------|-------|
| Gemini-2.5-Flash | 82.58 | 89.88 | 14.46 | 17.57 |
| Sonnet-4.0 | 88.77 | 94.58 | 4.24 | 7.52 |
| GPT-4.1 | 90.28 | 95.29 | 4.10 | 7.04 |
| o3 | **94.28** | **97.25** | **4.09** | **5.25** |
| Gemini-3.0-Pro | 89.13 | 94.50 | 6.04 | 9.27 |
| **Mean** | **89.01** | **94.30** | **6.59** | **9.33** |

**Open-source VLMs** (worst cases):
- Aya-Vision-8B: F1 0.23, CER 229.30%, WER 253.09%
- Llama-4-Scout: F1 0.61, CER 217.90%
- Best open-source: F1 82% (Qwen-2.5-VL-72B)

**Bottom line**: Open-source VLMs collapse on OCR. This is the primary driver of their poor multimodal performance — not reasoning ability.

---

## 4. Four Question Representations (Different OCR Demands)

These are the four formats VMMU designed as their diagnostic framework (Section 3.1, Figure 4):

| Format | How It Looks | OCR Required? | What It Tests |
|--------|-------------|---------------|---------------|
| **(A) Text-only** | Pure text question + options, no image at all | None | How much can the VLM guess from priors? (25.9% random → 51% actual) |
| **(B) Text-in-image-MM** | Full screenshot of exam page with text + diagram as one image | VLM must OCR EVERYTHING from image | Baseline: can they answer in the natural format? |
| **(C) Split-MM (VMMU's improvement)** | Question/options as plain text, visual evidence as a separate image | VLM only needs to OCR the visual crop | Does removing text-OCR burden help? (+6pp for all models) |
| **(D) Integrated-MM (VMMU's default)** | Question text, options, and visual evidence ALL interleaved in one image | VLM must read dense Vietnamese text AND understand visual simultaneously | The hardest setting — tests joint reading + grounding + reasoning |

**The insight**: By comparing (C) vs (D), they isolated the "layout interference" problem. The +6pp gain when you separate text from image proves that the bottleneck isn't reading or seeing — it's DEALING with messy mixed layouts.

---

## 5. Split-MM Construction (How They Created Format C)

For each question:
1. Used o3 to OCR-transcribe the question text and options from the original exam screenshot
2. Extracted/cropped the visual evidence (diagram, table, graph) from the image
3. Removed any text overlapped with the visual
4. Placed the visual crop on a white canvas
5. The question + options are provided as plain text in the API call

This means in Split-MM, the VLM receives:
- **Text input**: "Câu 5: ... A. ... B. ... C. ... D. ..."
- **Image input**: Just the diagram/table/graph on a white background
- The VLM never has to OCR the question text — it's already plain text

---

## 6. Modality Classification (Text-only vs Multimodal)

To automatically filter out text-only questions:

1. **Binarize**: Grayscale + adaptive thresholding
2. **Detect**: Connected components via contours
3. **Classify**: Geometric rules separate text-like blocks from non-text graphics
4. **Decision**: If at least one non-text graphic exists → multimodal. Otherwise → text-only.

**Human verification**: Three native speakers review all classifications.

---

## Summary: The Three OCRs Side by Side

| | Tesseract (Layout) | o3 (Transcription) | VLM (Inference) |
|---|---|---|---|
| **Stage** | Data curation | OCR evaluation | End-to-end evaluation |
| **Tool** | Tesseract | o3 + human | Gemini, GPT-4, Claude, etc. |
| **What it reads** | "Câu", "Câu 5", "Dùng dữ kiện..." | ALL text in image | Depends on format (C vs D) |
| **Quality** | Good enough for layout | F1 97.25% (near-perfect) | Mean F1 94.30% (proprietary) |
| **Why use it** | Find WHERE questions are | Create ground truth | Actually answer the MCQ |
| **Not used for** | Reading content | Layout detection | Creating ground truth |

---

## 7. Reproducing VMMU's Four Formats — Our Approach

We collect in **Split-MM format** (text in JSON, image as separate file) and generate the other 3 formats programmatically.

### Our Collection Format (Split-MM)

```json
{
  "id": "Bangla_0001",
  "image": "images/Bangla_0001.png",
  "question": {"bn": "বাংলা প্রশ্ন..."},
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "ground_truth": "C",
  "description": {"bn": "ব্যাখ্যা..."},
  "subject": "পদার্থবিজ্ঞান",
  "visual_type": "diagram",
  "source_page": 42
}
```

### Generating All 4 Formats

**Script**: `generate_formats_final.py`

| Form Split-MM → Generate | How |
|--------------------------|-----|
| **Text-only** | Trivial — just drop the `image` field and output as .txt |
| **Split-MM** | Already collected |
| **Text-in-image-MM** | Render question text on white canvas, place image below |
| **Integrated-MM** | Overlay question text ON TOP of the visual image |

### CRITICAL: Bangla Font Rendering

PIL's `ImageFont` and matplotlib **cannot** render Bengali text correctly. Both lack HarfBuzz-based OpenType shaping. Without shaping:
- Conjunct ligatures (যুক্তাক্ষর like ক+ষ+ণ=ক্ষ্ণ) become broken characters
- Vowel signs (কার) detach from consonants
- Output is unreadable

**Fix**: Use Playwright (Chromium) — Chromium has HarfBuzz built in.

```python
# DON'T:
img = Image.open("diagram.png")
draw = ImageDraw.Draw(img)
draw.text((10, 10), "বাংলা", font=ImageFont.truetype("font.ttf", 24))  # BROKEN

# DO (via Playwright):
html = f'''
<html><body style="font-family: Noto Sans;">
  <div>বাংলা পাঠ্য</div>
  <img src="data:image/png;base64,...">
</body></html>'''
page.set_content(html)
page.screenshot(full_page=True)  # CORRECT Bengali rendering
```

### Font Requirements
| Font | Coverage | Verdict |
|------|----------|---------|
| NotoSansBengali-Regular.ttf | Bengali ONLY | ❌ Missing Latin (A/B/C/D, numbers) |
| NotoSans-Regular.ttf | Bengali + Latin | ✅ Use this |

### Batch Generation Command
```bash
python generate_formats_final.py
```

Takes ~10s per 100 questions. For 2000 questions: ~3-4 minutes. Output in `formats_final/` folder.
