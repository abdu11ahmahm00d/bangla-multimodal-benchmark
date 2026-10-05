import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pyarrow.parquet as pq
from PIL import Image
import io as io_module

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

existing = set(os.listdir(save_dir))
print(f"Already have: {len(existing)} images")

# Find cached parquet files
cache_base = os.path.expanduser(r"~\.cache\huggingface\hub")
import glob as g

parquet_files = g.glob(
    cache_base + r"\**\datasets--anvo25--vmmu\**\*.parquet", recursive=True
)
print(f"Cached parquet files: {len(parquet_files)}")
for pf in parquet_files:
    size_mb = os.path.getsize(pf) / 1024 / 1024
    print(f"  {os.path.basename(pf)}: {size_mb:.1f} MB")

target_subjects = {"Biology", "DrivingTest", "Physics"}

for pf in sorted(parquet_files):
    print(f"\nProcessing {os.path.basename(pf)}...")
    table = pq.read_table(pf)
    print(f"Rows: {len(table)}")

    # Get subject column
    subjects = table.column("subject").to_pylist()
    ids = table.column("ID").to_pylist()

    downloaded = 0
    # Find indices of target subjects not yet downloaded
    for i in range(len(table)):
        if subjects[i] in target_subjects and ids[i] not in existing:
            try:
                row = table.slice(i, 1)
                img_bytes = row.column("image")[0].as_py()["bytes"]
                img = Image.open(io_module.BytesIO(img_bytes))
                img.save(os.path.join(save_dir, ids[i]))
                downloaded += 1
                existing.add(ids[i])
                if downloaded % 20 == 0:
                    print(f"  {downloaded}...")
            except Exception as e:
                print(f"  Error {ids[i]}: {e}")

    print(f"Downloaded {downloaded} from {os.path.basename(pf)}")

# Check if we need the second parquet file
final = {}
for f in os.listdir(save_dir):
    if f.endswith(".png"):
        s = f.split("_")[0]
        final[s] = final.get(s, 0) + 1

print("\nFinal counts:")
for k, v in sorted(final.items()):
    print(f"  {k}: {v}")

missing = [s for s in target_subjects if final.get(s, 0) == 0]
if missing:
    print(f"\nStill missing subjects: {missing}")
    print("Need to locate second parquet file")
else:
    print("\nAll subjects covered!")
