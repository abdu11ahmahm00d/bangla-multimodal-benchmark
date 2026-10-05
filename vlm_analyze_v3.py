import sys, io, os, json, base64

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image
from google import genai
from secrets_loader import key
GEMINI_KEY = key('Google AI Studio General')
client = genai.Client(api_key=GEMINI_KEY)

os.environ["TESSDATA_PREFIX"] = os.path.expanduser(r"~\.opencode\tessdata")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

img_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
out_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
os.makedirs(out_dir, exist_ok=True)

with open(meta_path, encoding="utf-8") as f:
    all_meta = {m["ID"]: m for m in json.load(f)}

corpus_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
seen = {}
with open(corpus_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            s = r["subject"]
            if s not in seen:
                seen[s] = r["ID"]

print("Subjects:", list(seen.keys()))

for subject, img_id in seen.items():
    img_path = os.path.join(img_dir, img_id)
    if not os.path.exists(img_path):
        print(f"SKIP {subject}")
        continue

    meta = all_meta.get(img_id, {})
    gt = meta.get("ground_truth", "?")

    # OCR
    img = Image.open(img_path)
    ocr_result = pytesseract.image_to_string(img, lang="vie+eng")
    ocr_lines = [l.strip() for l in ocr_result.split("\n") if l.strip()]

    # VLM
    try:
        with open(img_path, "rb") as f:
            img_data = f.read()
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Describe this Vietnamese exam question in detail:\n"
                "1. QUESTION TEXT (exact Vietnamese)\n"
                "2. VISUAL ELEMENTS (diagrams, tables, charts, maps, symbols)\n"
                "3. LAYOUT (text/visual arrangement, reading order)\n"
                "4. ANSWER OPTIONS A/B/C/D\n"
                "5. What visual evidence is needed to pick the correct answer?",
                genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
            ],
        )
        vlm_text = response.text
    except Exception as e:
        vlm_text = f"VLM ERROR: {e}"

    record = {
        "ID": img_id,
        "subject": subject,
        "ground_truth": gt,
        "ocr_text": "\n".join(ocr_lines),
        "ocr_line_count": len(ocr_lines),
        "vlm_analysis": vlm_text,
    }

    out_path = os.path.join(out_dir, subject + ".json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)

    preview = vlm_text[:400].replace("\n", " | ")
    print(f"{subject} (GT={gt}): OCR={len(ocr_lines)}ln VLM={len(vlm_text)}ch")
    print(f"  {preview}")
    print()
