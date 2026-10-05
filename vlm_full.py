import sys, io, os, json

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
progress_path = os.path.join(out_dir, "_done.txt")

with open(meta_path, encoding="utf-8") as f:
    all_meta = json.load(f)
meta_by_id = {m["ID"]: m for m in all_meta}

# Get available images - pick 3 per subject for variety
from collections import defaultdict

subject_images = defaultdict(list)
for m in all_meta:
    s = m["subject"]
    if os.path.exists(os.path.join(img_dir, m["ID"])):
        subject_images[s].append(m["ID"])

done_ids = set()
if os.path.exists(progress_path):
    with open(progress_path, encoding="utf-8") as f:
        for line in f:
            done_ids.add(line.strip())

to_analyze = []
for s, ids in subject_images.items():
    count = 0
    for img_id in ids:
        if count >= 3:
            break
        if img_id not in done_ids:
            to_analyze.append((s, img_id))
            done_ids.add(img_id)
            count += 1

if not to_analyze:
    # already have 3 each - just check what we have
    print("All subjects already have 3 analyses. Checking existing...")
    for f in sorted(os.listdir(out_dir)):
        if f.endswith(".json") and f != "_state.json":
            with open(os.path.join(out_dir, f), encoding="utf-8") as fp:
                r = json.load(fp)
            print(
                f"  {r['subject']}: OCR={r['ocr_line_count']}ln VLM={len(r.get('vlm_analysis', ''))}ch"
            )

print(f"\nAnalyzing {len(to_analyze)} images...")

for subject, img_id in to_analyze:
    img_path = os.path.join(img_dir, img_id)
    meta = meta_by_id.get(img_id, {})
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
                "Describe this Vietnamese exam question image in detail. I cannot see it. Cover:\n"
                "1. QUESTION TEXT (exact Vietnamese)\n"
                "2. VISUAL ELEMENTS (diagrams, charts, tables, maps, graphs, symbols, chemical structures)\n"
                "3. LAYOUT ARRANGEMENT (how text and visuals are positioned)\n"
                "4. ANSWER CHOICES A/B/C/D (list each fully)\n"
                "5. What visual information is essential to answer correctly?",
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

    safe_name = (
        subject + "_" + img_id.split("_")[1]
        if "_" in img_id
        else img_id.replace(".png", "")
    )
    out_path = os.path.join(out_dir, f"{subject}_{safe_name}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)

    with open(progress_path, "a", encoding="utf-8") as f:
        f.write(img_id + "\n")

    preview = vlm_text[:300].replace("\n", " | ")
    print(
        f"{subject} #{img_id[:20]} (GT={gt}): OCR={len(ocr_lines)}ln VLM={len(vlm_text)}ch"
    )
    print(f"  {preview}")
    print()
