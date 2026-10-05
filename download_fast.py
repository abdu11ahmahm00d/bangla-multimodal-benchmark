import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from datasets import load_dataset

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

existing = set(os.listdir(save_dir))
print(f"Already have: {len(existing)} images")

from collections import Counter

existing_subs = Counter(x.split("_")[0] for x in existing)
print("Current subjects:")
for k, v in sorted(existing_subs.items()):
    print(f"  {k}: {v}")

# Load without streaming — caches parquet locally, faster access
print("Loading dataset (without streaming)...")
ds = load_dataset("anvo25/vmmu", split="full_vqa")
print(f"Dataset loaded: {len(ds)} rows")

downloaded = 0
for i in range(len(ds)):
    row = ds[i]
    img_id = row["ID"]
    if img_id in existing:
        continue

    try:
        img = row["image"]
        img.save(os.path.join(save_dir, img_id))
        downloaded += 1
        existing.add(img_id)
        if downloaded % 100 == 0:
            print(f"  Downloaded {downloaded}...")
    except Exception as e:
        print(f"  Error {img_id}: {e}")

print(f"\nDone. Downloaded {downloaded} new images")
print("Final counts:")
final = Counter(x.split("_")[0] for x in os.listdir(save_dir) if x.endswith(".png"))
for k, v in sorted(final.items()):
    print(f"  {k}: {v}")
print(f"  Total: {sum(final.values())}")
