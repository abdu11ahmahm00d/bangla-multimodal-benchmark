import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image

os.environ["TESSDATA_PREFIX"] = os.path.expanduser(r"~\.opencode\tessdata")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

img_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
corpus_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
log_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_progress.txt"

# Load metadata JSON
with open(meta_path, "r", encoding="utf-8") as f:
    metadata = json.load(f)

# Build quick lookup by ID
meta_by_id = {item["ID"]: item for item in metadata}

# Find all downloaded images
all_images = [f for f in os.listdir(img_dir) if f.endswith(".png")]
all_images.sort()

# Check what we've already done
done_ids = set()
if os.path.exists(log_path):
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            done_ids.add(line.strip())

processed = 0
skipped = 0
with open(corpus_path, "a", encoding="utf-8") as out:
    for fname in all_images:
        img_id = fname
        if img_id in done_ids:
            skipped += 1
            continue

        img_path = os.path.join(img_dir, fname)
        meta = meta_by_id.get(img_id, {})

        try:
            img = Image.open(img_path)

            # OCR with Vietnamese + English
            ocr_text = pytesseract.image_to_string(img, lang="vie+eng")

            record = {
                "ID": img_id,
                "subject": meta.get("subject", ""),
                "ground_truth": meta.get("ground_truth", ""),
                "vn_prompt": meta.get("vn_prompt", ""),
                "en_prompt": meta.get("en_prompt", ""),
                "multiple_question": meta.get("multiple_question", False),
                "ocr_text": ocr_text.strip(),
                "ocr_line_count": len([l for l in ocr_text.split("\n") if l.strip()]),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

            with open(log_path, "a", encoding="utf-8") as log:
                log.write(img_id + "\n")

            processed += 1
            if processed % 50 == 0:
                print(f"  OCRed {processed} images...")

        except Exception as e:
            print(f"  ERROR on {fname}: {e}")
            continue

print(f"\nDone! Processed: {processed}, Skipped (already done): {skipped}")
print(f"Corpus saved to: {corpus_path}")
print(f"Progress log: {log_path}")
