import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from datasets import load_dataset
from PIL import Image

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

# Check what we already have
existing = set()
for f in os.listdir(save_dir):
    if f.endswith(".png"):
        existing.add(f)
print(f"Already have: {len(existing)} images")

# Count by subject
from collections import Counter

existing_subjects = Counter()
for f in existing:
    s = f.split("_")[0]
    existing_subjects[s] += 1
for k, v in sorted(existing_subjects.items()):
    print(f"  {k}: {v}")

# Download the full dataset, but skip existing
ds = load_dataset("anvo25/vmmu", split="full_vqa", streaming=True)

downloaded = 0
errors = 0
target_subjects = {
    "Biology",
    "DrivingTest",
    "Physics",
    "Math",
    "IQTest",
    "Chemistry",
    "Geography",
}

print(f"\nStreaming dataset to fill remaining subjects...")
for i, row in enumerate(ds):
    img_id = row["ID"]
    if img_id in existing:
        continue

    subject = row["subject"]
    # Only download if we're missing some from this subject
    if existing_subjects.get(subject, 0) < 500:  # download up to 500 per subject
        try:
            img = row["image"]
            img.save(os.path.join(save_dir, img_id))
            downloaded += 1
            existing_subjects[subject] = existing_subjects.get(subject, 0) + 1
            if downloaded % 50 == 0:
                print(f"  Downloaded {downloaded} new images so far...")
                print(f"  Subjects: {dict(existing_subjects)}")
        except Exception as e:
            errors += 1
            if errors <= 3:
                print(f"  Error on {img_id}: {e}")

print(f"\nDone. Downloaded {downloaded} new images. Errors: {errors}")
print("Final subject counts:")
for k, v in sorted(existing_subjects.items()):
    print(f"  {k}: {v}")
