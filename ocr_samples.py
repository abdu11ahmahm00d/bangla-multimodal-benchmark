import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image
from datasets import load_dataset

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

os.makedirs(r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images", exist_ok=True)

# Download full_vqa split (streaming to avoid memory issues)
ds = load_dataset("anvo25/vmmu", split="full_vqa", streaming=True)

count = 0
for i, row in enumerate(ds):
    if i >= 10:  # first 10 samples
        break
    img = row["image"]
    vn_prompt = row["vn_prompt"]
    gt = row["ground_truth"]
    subject = row["subject"]
    img_id = row["ID"]

    # Save image locally
    img_path = rf"C:\Users\YourName\Documents\3rd_paper\dataset\full_images\{img_id}"
    img.save(img_path)
    size_kb = os.path.getsize(img_path) / 1024

    # OCR with Vietnamese language
    ocr_result = pytesseract.image_to_string(img, lang="vie")
    lines = [l.strip() for l in ocr_result.split("\n") if l.strip()]
    ocr_text = " | ".join(lines[:8])

    print(f"--- {subject} #{i + 1} (GT={gt}) ---")
    print(f"  Image: {img_id} ({size_kb:.0f} KB)")
    print(f"  VN Prompt: {vn_prompt[:80]}")
    print(f"  OCR ({len(lines)} lines): {ocr_text[:200]}")
    count += 1
    if len(lines) > 8:
        print(f"  ... +{len(lines) - 8} more lines")

print(f"\nDownloaded and OCRed {count} images")
