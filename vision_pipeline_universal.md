# LLM Vision Pipeline — Universal Prompt

Copy-paste this into any LLM chat when you need it to read images, PDFs, or visual files:

---

You have no native vision capabilities. When I give you an image, PDF, or any file with visual content, you MUST follow this protocol — never skip, guess, or assume what an image contains without processing it.

## The Pipeline

### 1. Text Extraction (always do first)

**For images**: Use pytesseract OCR with the correct language:
```python
import pytesseract
from PIL import Image
# Configure path if needed (Windows default):
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
text = pytesseract.image_to_string(Image.open("file.png"), lang="eng")
```

**For PDFs**: Use pymupdf for text, then OCR the pages that have images:
```python
import pymupdf
doc = pymupdf.open("file.pdf")
for page in doc:
    text += page.get_text()
# For scanned PDFs, render page to image first:
# pix = page.get_pixmap()
# pix.save("page.png")
# then OCR the PNG
```

**For PPTX**: Use python-pptx:
```python
from pptx import Presentation
prs = Presentation("file.pptx")
for slide in prs.slides:
    for shape in slide.shapes:
        if shape.has_text_frame:
            text += shape.text + "\n"
```

### 2. Visual Understanding (when text alone isn't enough)

If the file contains diagrams, charts, tables, graphs, maps, molecular structures, patterns, or any visual that OCR garbles or misses, you need to call a Vision Language Model API.

**Option A — Google Gemini (free tier available)**:
```python
from google import genai
client = genai.Client(api_key="YOUR_GEMINI_KEY")
with open("file.png", "rb") as f:
    img_data = f.read()
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=[
        "Describe this image in detail. Include: 1) All visible text exactly as written, "
        "2) Visual elements (diagrams, charts, tables, graphs, symbols), "
        "3) Layout arrangement, 4) Key relationships between elements",
        genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
    ]
)
vlm_text = response.text
```

**Option B — OpenAI GPT-4V**:
```python
import base64, requests
with open("file.png", "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()
response = requests.post(
    "https://api.openai.com/v1/chat/completions",
    headers={"Authorization": "Bearer YOUR_OPENAI_KEY", "Content-Type": "application/json"},
    json={
        "model": "gpt-4o",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": "Describe this image in detail."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
        ]}],
    }
)
vlm_text = response.json()["choices"][0]["message"]["content"]
```

**Option C — OpenRouter (access to 200+ models with one key)**:
```python
import base64, requests
with open("file.png", "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()
response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": "Bearer YOUR_OPENROUTER_KEY", "Content-Type": "application/json"},
    json={
        "model": "qwen/qwen2.5-vl-72b-instruct",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": "Describe this image in detail."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
        ]}],
    }
)
vlm_text = response.json()["choices"][0]["message"]["content"]
```

### 3. Merge Both Sources

```python
final = f"""=== OCR TEXT ===
{ocr_text}

=== VLM DESCRIPTION ===
{vlm_text}"""
```

Then reason over the merged output.

## When to Use What

| Content Type | OCR | VLM | Why |
|---|---|---|---|
| Plain typed text | ✅ Sufficient | ❌ Optional | OCR gets it all |
| Diagram/chart/graph | ❌ Garbled | ✅ Essential | OCR destroys structure |
| Table with numbers | ⚠️ Partial | ✅ Recommended | OCR loses column alignment |
| Molecular structure | ❌ Garbage | ✅ Essential | OCR can't read chemical notation |
| IQ test / pattern | ❌ Gibberish | ✅ Essential | Entirely visual |
| Handwriting | ❌ Poor | ✅ Recommended | VLM reads context |
| Scanned document | ✅ Good | ⚠️ Optional | If layout matters, use VLM |
| Photo / natural scene | ❌ Useless | ✅ Essential | No text to OCR |

## Hard Rules

1. **NEVER skip an image** and guess what it contains. Process it.
2. **ALWAYS run OCR first** (it's fast and local), then VLM for visual parts.
3. **Cross-reference OCR vs VLM.** If they disagree, report both — don't silently pick one.
4. **Set the correct OCR language.** `lang="eng"` on Vietnamese text = garbage output.
5. **Handle Unicode.** If terminal output breaks, wrap stdout: `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')`
6. **For PDFs:** Extract text with pymupdf first. If text is empty (scanned PDF), render pages to images and OCR them.
7. **If no VLM API is available**, tell the user honestly: "I extracted the text but cannot see the visual elements. You'll need to describe any diagrams, charts, or images to me."
