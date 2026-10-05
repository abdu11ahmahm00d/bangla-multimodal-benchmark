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
meta_by_id = {m["ID"]: m for m in all_meta}

# Already VLM'd
done = set()
if os.path.exists(tracker):
    with open(tracker, encoding="utf-8") as f:
        for line in f:
            done.add(line.strip())
print(f"Already VLMd: {len(done)}")

# IDs sorted by subject for balanced sampling
from collections import defaultdict

subject_ids = defaultdict(list)
for m in all_meta:
    if os.path.exists(os.path.join(img_dir, m["ID"])):
        subject_ids[m["subject"]].append(m["ID"])
for s in subject_ids:
    subject_ids[s].sort()

# Pick ALL undones, but limit batch to 50
to_analyze = []
for s in sorted(subject_ids.keys()):
    for img_id in subject_ids[s]:
        if img_id not in done and len(to_analyze) < 50:
            to_analyze.append((s, img_id))

if not to_analyze:
    print("Nothing to do")
else:
    print(f"This batch: {len(to_analyze)} images")

processed = 0
for subject, img_id in to_analyze:
    img_path = os.path.join(img_dir, img_id)
    meta = meta_by_id.get(img_id, {})
    gt = meta.get("ground_truth", "?")

    try:
        with open(img_path, "rb") as f:
            img_data = f.read()
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Describe this Vietnamese exam question image. Include:\n"
                "1. QUESTION TEXT (exact Vietnamese)\n"
                "2. VISUAL ELEMENTS (diagrams, tables, charts, graphs, symbols)\n"
                "3. ANSWER CHOICES A/B/C/D/E\n"
                "4. What visual info is needed to answer?",
                genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
            ],
        )
        vlm_text = response.text
    except Exception as e:
        vlm_text = "[VLM ERROR: " + str(e) + "]"

    record = {
        "ID": img_id,
        "subject": subject,
        "ground_truth": gt,
        "vlm_analysis": vlm_text,
    }

    key = img_id.split("_")[1]
    out_path = os.path.join(out_dir, f"{subject}_{key}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    with open(tracker, "a", encoding="utf-8") as f:
        f.write(img_id + "\n")
    done.add(img_id)
    processed += 1

    if processed % 10 == 0:
        print(f"  {processed}/{len(to_analyze)} - last: {subject} {img_id[:20]}")

print(f"\nBatch done: {processed} new VLM analyses")
total = len(
    [f for f in os.listdir(out_dir) if f.endswith(".json") and f != "_state.json"]
)
print(f"Total VLM analyses: {total}")
