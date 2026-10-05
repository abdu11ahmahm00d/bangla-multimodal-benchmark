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

with open(meta_path, "r", encoding="utf-8") as f:
    metadata = json.load(f)
meta_by_id = {item["ID"]: item for item in metadata}

all_images = sorted([f for f in os.listdir(img_dir) if f.endswith(".png")])

done_ids = set()
if os.path.exists(log_path):
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            done_ids.add(line.strip())

remaining = [f for f in all_images if f not in done_ids]
batch_size = 75
to_process = remaining[:batch_size]

print(
    f"Total: {len(all_images)} | Already done: {len(done_ids)} | This batch: {len(to_process)} | Remaining: {len(remaining) - len(to_process)}"
)

processed = 0
with open(corpus_path, "a", encoding="utf-8") as out:
    for fname in to_process:
        img_path = os.path.join(img_dir, fname)
        meta = meta_by_id.get(fname, {})
        try:
            img = Image.open(img_path)
            ocr_text = pytesseract.image_to_string(img, lang="vie+eng")
            record = {
                "ID": fname,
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
                log.write(fname + "\n")
            processed += 1
            if processed % 50 == 0:
                print(f"  OCRed {processed} in this batch")
        except Exception as e:
            print(f"  ERROR {fname}: {e}")
            continue

print(f"Batch done. Processed: {processed}")
remaining_after = len(all_images) - len(done_ids) - processed
print(f"Fully remaining (next batch): {remaining_after}")
