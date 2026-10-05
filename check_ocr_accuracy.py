import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image
from google import genai

os.environ["TESSDATA_PREFIX"] = os.path.expanduser(r"~\.opencode\tessdata")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
from secrets_loader import key
GEMINI_KEY = key('Google AI Studio General')
client = genai.Client(api_key=GEMINI_KEY)

img_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
corpus_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"

# Load OCR corpus
ids = []
with open(corpus_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            ids.append(r)

total = len(ids)
total_chars = sum(len(r.get("ocr_text", "")) for r in ids)
avg_lines = sum(r.get("ocr_line_count", 0) for r in ids) / total if total else 0

print("=== OCR CORPUS STATS ===")
print("Total images OCRd: " + str(total))
print("Total OCR chars: " + str(total_chars))
print("Avg chars per image: " + str(round(total_chars / total)) if total else "0")
print("Avg lines per image: " + str(round(avg_lines, 1)))

# Count completely empty/trash OCR
empty = sum(1 for r in ids if len(r.get("ocr_text", "").strip()) < 10)
print(
    "Near-empty OCR (<10 chars): "
    + str(empty)
    + " ("
    + str(round(empty / total * 100, 1))
    + "%)"
)

# Count by subject
from collections import Counter

subjects = Counter(r["subject"] for r in ids)
print("\n=== BY SUBJECT ===")
for k, v in sorted(subjects.items()):
    sub_recs = [r for r in ids if r["subject"] == k]
    avg_sub = sum(r.get("ocr_line_count", 0) for r in sub_recs) / len(sub_recs)
    print(
        "  "
        + k
        + ": "
        + str(v)
        + " questions, avg "
        + str(round(avg_sub, 1))
        + " lines"
    )

# Spot-check 3 images: get Gemini's transcription vs Tesseract
print("\n=== SPOT CHECK: Tesseract vs Gemini (3 samples) ===")
import random

random.seed(42)
samples = random.sample(ids, min(3, total))

for s in samples:
    img_id = s["ID"]
    img_path = os.path.join(img_dir, img_id)
    if not os.path.exists(img_path):
        continue

    tesseract_text = s.get("ocr_text", "")

    with open(img_path, "rb") as f:
        img_data = f.read()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            "Transcribe ALL Vietnamese text visible in this image exactly as written, "
            "including the question, options, and any text in diagrams. Return only the transcription.",
            genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
        ],
    )
    gemini_text = response.text

    t_chars = len(tesseract_text)
    g_chars = len(gemini_text)

    print("\n  " + s["subject"] + " | " + img_id[:30])
    print(
        "  Tesseract: "
        + str(t_chars)
        + " chars, "
        + str(s.get("ocr_line_count", 0))
        + " lines"
    )
    print("  Gemini:    " + str(g_chars) + " chars")
    print("  Tesseract[:200]: " + tesseract_text[:200].replace("\n", " | "))
    print("  Gemini[:200]:   " + gemini_text[:200].replace("\n", " | "))
