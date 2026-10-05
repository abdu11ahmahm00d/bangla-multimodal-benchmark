import sys, io, os, json, base64, requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image

os.environ["TESSDATA_PREFIX"] = os.path.expanduser(r"~\.opencode\tessdata")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

from secrets_loader import key

OPENROUTER_KEY = key("OpenRouter API Key")

img_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
out_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
os.makedirs(out_dir, exist_ok=True)

with open(meta_path, encoding="utf-8") as f:
    all_meta = {m["ID"]: m for m in json.load(f)}

# Use the 446 already OCR'd images - pick 1 per subject
corpus_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
seen = {}
with open(corpus_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            s = r["subject"]
            if s not in seen:
                seen[s] = r["ID"]

print("Subjects to analyze:", list(seen.keys()))

for subject, img_id in seen.items():
    img_path = os.path.join(img_dir, img_id)
    if not os.path.exists(img_path):
        print(f"SKIP {subject}: {img_id} not found")
        continue

    meta = all_meta.get(img_id, {})
    gt = meta.get("ground_truth", "?")

    # Step 1: OCR with Vietnamese
    img = Image.open(img_path)
    ocr_result = pytesseract.image_to_string(img, lang="vie+eng")
    ocr_lines = [l.strip() for l in ocr_result.split("\n") if l.strip()]

    # Step 2: VLM via OpenRouter using Qwen2.5-VL-72B (strong vision)
    with open(img_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "qwen/qwen2.5-vl-72b-instruct",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "You are analyzing a Vietnamese multimodal exam question from the VMMU benchmark. "
                                    "Describe this image in detail, covering:\n"
                                    "1. QUESTION - What does it ask?\n"
                                    "2. VISUAL ELEMENTS - What diagrams, charts, tables, graphs, maps, or symbols are shown?\n"
                                    "3. LAYOUT - How text and visuals are arranged\n"
                                    "4. ANSWER OPTIONS A/B/C/D/E\n"
                                    "5. KEY RELATIONSHIP - What visual information is needed to answer?\n"
                                    "Be detailed and specific."
                                ),
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_b64}"
                                },
                            },
                        ],
                    }
                ],
                "max_tokens": 1024,
            },
            timeout=60,
        )
        result = response.json()
        vlm_text = result["choices"][0]["message"]["content"]
    except Exception as e:
        vlm_text = f"ERROR: {e}"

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

    print(f"=== {subject} (GT={gt}) ===")
    print(f"  OCR: {len(ocr_lines)} lines")
    print(f"  VLM: {len(vlm_text)} chars")
    print(f"  VLM[:500]: {vlm_text[:500]}")
    print()
