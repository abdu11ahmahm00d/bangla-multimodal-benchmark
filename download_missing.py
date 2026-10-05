import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import requests
import pyarrow.parquet as pq
from PIL import Image
import io as io_module

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

existing = set(os.listdir(save_dir))
print(f"Already have: {len(existing)} images")

from collections import Counter

existing_subs = Counter(x.split("_")[0] for x in existing)
print("Current:", dict(existing_subs))

target_subjects = ["Biology", "DrivingTest", "Physics"]
# Check subjects we already have
need_subjects = [s for s in target_subjects if existing_subs.get(s, 0) < 300]
print(f"Need subjects: {need_subjects}")

# Stream download the second parquet file
url = "https://huggingface.co/datasets/anvo25/vmmu/resolve/main/data/full_vqa-00001-of-00002.parquet"
local_path = os.path.join(save_dir, "..", "full_vqa-00001-of-00002.parquet")
local_path = os.path.normpath(local_path)

if not os.path.exists(local_path):
    print(f"Downloading second parquet (streaming)...")
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        chunk_size = 8192 * 16
        with open(local_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=chunk_size):
                f.write(chunk)
                downloaded += len(chunk)
                if total and downloaded % (50 * 1024 * 1024) < chunk_size:
                    pct = downloaded / total * 100
                    print(
                        f"  {downloaded / 1024 / 1024:.0f}/{total / 1024 / 1024:.0f} MB ({pct:.0f}%)"
                    )

print(f"Parquet downloaded: {os.path.getsize(local_path) / 1024 / 1024:.1f} MB")

table = pq.read_table(local_path)
print(f"Rows: {len(table)}")

subjects = table.column("subject").to_pylist()
ids = table.column("ID").to_pylist()

downloaded = 0
for i in range(len(table)):
    if subjects[i] in need_subjects and ids[i] not in existing:
        try:
            row = table.slice(i, 1)
            img_bytes = row.column("image")[0].as_py()["bytes"]
            img = Image.open(io_module.BytesIO(img_bytes))
            img.save(os.path.join(save_dir, ids[i]))
            downloaded += 1
            if downloaded % 50 == 0:
                print(f"  Saved {downloaded} images...")
        except Exception as e:
            print(f"  Error {ids[i]}: {e}")

print(f"\nSaved {downloaded} new images from missing subjects")
final = Counter(x.split("_")[0] for x in os.listdir(save_dir) if x.endswith(".png"))
for k, v in sorted(final.items()):
    print(f"  {k}: {v}")
