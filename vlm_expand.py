import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from google import genai
from secrets_loader import key
GEMINI_KEY = key('Google AI Studio General')
client = genai.Client(api_key=GEMINI_KEY)

img_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
out_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
os.makedirs(out_dir, exist_ok=True)
tracker = os.path.join(out_dir, "_vlm_done.txt")

with open(meta_path, encoding="utf-8") as f:
    all_meta = json.load(f)

# Images already VLM'd
done = set()
if os.path.exists(tracker):
    with open(tracker, encoding="utf-8") as f:
        for line in f:
            done.add(line.strip())

# Pick 3 per subject from the OCR corpus (sorted by ID for consistency)
corpus = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
from collections import defaultdict

subject_ids = defaultdict(list)
with open(corpus, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            subject_ids[r["subject"]].append(r["ID"])

to_analyze = []
for s, ids in sorted(subject_ids.items()):
    ids.sort()
    count = 0
    for img_id in ids:
        if img_id not in done and count < 3:
            to_analyze.append((s, img_id))
            count += 1

if not to_analyze:
    print("Already have 3 per subject — checking count")
    for f in sorted(os.listdir(out_dir)):
        if f.endswith(".json") and f != "_state.json":
            with open(os.path.join(out_dir, f), encoding="utf-8") as fp:
                r = json.load(fp)
            print(f"  {r['subject']}: {r['ID'][:30]}")

print(f"\nAnalyzing {len(to_analyze)} images...")

for subject, img_id in to_analyze:
    img_path = os.path.join(img_dir, img_id)
    if not os.path.exists(img_path):
        continue

    meta = {m["ID"]: m for m in all_meta}.get(img_id, {})
    gt = meta.get("ground_truth", "?")

    try:
        with open(img_path, "rb") as f:
            img_data = f.read()
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Describe this Vietnamese exam question image in detail. Include:\n"
                "1. QUESTION TEXT (exact Vietnamese)\n"
                "2. VISUAL ELEMENTS (diagrams, tables, charts, graphs, symbols, maps)\n"
                "3. LAYOUT (text/visual arrangement)\n"
                "4. ANSWER CHOICES A/B/C/D\n"
                "5. What visual info is needed to answer correctly?",
                genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
            ],
        )
        vlm_text = response.text

        record = {
            "ID": img_id,
            "subject": subject,
            "ground_truth": gt,
            "vlm_analysis": vlm_text,
        }

        key = img_id.split("_")[1] if "_" in img_id else img_id.replace(".png", "")
        out_path = os.path.join(out_dir, f"{subject}_{key}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        with open(tracker, "a", encoding="utf-8") as f:
            f.write(img_id + "\n")
        done.add(img_id)

        print(f"{subject} #{img_id[:20]}: VLM={len(vlm_text)}ch")
    except Exception as e:
        print(f"ERROR {img_id}: {e}")

print(
    f"\nDone. Total VLM analyses: {len([f for f in os.listdir(out_dir) if f.endswith('.json') and f != '_state.json'])}"
)
