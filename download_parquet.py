import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq
from PIL import Image
import io as io_module

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

existing = set(os.listdir(save_dir))
print(f"Already have: {len(existing)} images")

from collections import Counter

existing_subs = Counter(x.split("_")[0] for x in existing)
print("Current:")
for k, v in sorted(existing_subs.items()):
    print(f"  {k}: {v}")

# Download parquet files
parquet_files = [
    "data/full_vqa-00000-of-00002.parquet",
    "data/full_vqa-00001-of-00002.parquet",
]

for parquet_file in parquet_files:
    print(f"\nDownloading {parquet_file}...")
    local_path = hf_hub_download(
        repo_id="anvo25/vmmu", filename=parquet_file, repo_type="dataset"
    )
    print(f"  Local: {local_path} ({os.path.getsize(local_path) / 1024 / 1024:.1f} MB)")

    table = pq.read_table(local_path)
    print(f"  Rows: {len(table)}")

    downloaded = 0
    for i in range(len(table)):
        row = table.slice(i, 1)
        img_id = row.column("ID")[0].as_py()
        if img_id in existing:
            continue

        try:
            img_bytes = row.column("image")[0].as_py()["bytes"]
            img = Image.open(io_module.BytesIO(img_bytes))
            img.save(os.path.join(save_dir, img_id))
            downloaded += 1
            existing.add(img_id)
            if downloaded % 200 == 0:
                print(f"  {downloaded} from this file...")
        except Exception as e:
            print(f"  Error {img_id}: {e}")

    print(f"  Downloaded {downloaded} from this parquet file")

print("\nFinal counts:")
final = Counter(x.split("_")[0] for x in os.listdir(save_dir) if x.endswith(".png"))
for k, v in sorted(final.items()):
    print(f"  {k}: {v}")
print(f"  Total: {sum(final.values())}")
