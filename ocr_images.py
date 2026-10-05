import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pytesseract
from PIL import Image

os.environ["TESSDATA_PREFIX"] = os.path.expanduser(r"~\.opencode\tessdata")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

# First, OCR the local random_subset samples
random_dir = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\random_subset"
import glob

all_images = []
for ext in ["*.png", "*.jpg"]:
    all_images.extend(glob.glob(os.path.join(random_dir, "**", ext), recursive=True))
all_images.sort()

print(f"Found {len(all_images)} local sample images\n")

for img_path in all_images[:8]:
    subject = os.path.basename(os.path.dirname(img_path))
    fname = os.path.basename(img_path)
    gt = None
    # Try to extract ground truth from filename (ends with _key_X_vqa.png)
    if "_key_" in fname:
        gt_part = fname.split("_key_")[1].split("_")[0]
        gt = gt_part

    img = Image.open(img_path)
    size_kb = os.path.getsize(img_path) / 1024

    # OCR with Vietnamese + English
    ocr_result = pytesseract.image_to_string(img, lang="vie+eng")
    lines = [l.strip() for l in ocr_result.split("\n") if l.strip()]

    print(f"=== {subject}: {fname} (GT={gt}) [{size_kb:.0f}KB] ===")
    for line in lines[:10]:
        print(f"  {line}")
    if len(lines) > 10:
        print(f"  ... +{len(lines) - 10} more")
    print()
