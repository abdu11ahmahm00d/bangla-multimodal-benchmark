import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from datasets import load_dataset
from PIL import Image

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

ds = load_dataset("anvo25/vmmu", split="full_vqa", streaming=True)

downloaded = 0
subjects_seen = set()
for i, row in enumerate(ds):
    subject = row["subject"]
    img_id = row["ID"]

    local_path = os.path.join(save_dir, img_id)
    if os.path.exists(local_path):
        continue

    img = row["image"]
    img.save(local_path)
    downloaded += 1
    subjects_seen.add(subject)

    if downloaded % 100 == 0:
        print(f"Downloaded {downloaded}/2548 images...")

print(f"\nDone. Downloaded {downloaded} new images to {save_dir}")
print(f"Subjects seen: {sorted(subjects_seen)}")
