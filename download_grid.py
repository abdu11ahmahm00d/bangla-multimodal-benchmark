import sys, io, os, json, concurrent.futures, urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

save_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\full_images"
os.makedirs(save_dir, exist_ok=True)

existing = set(os.listdir(save_dir))
print(f"Already have: {len(existing)} images")

from collections import Counter

existing_subs = Counter(x.split("_")[0] for x in existing)
print("Current:", dict(existing_subs))

# Use the metadata to find missing subjects and their images
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
with open(meta_path, encoding="utf-8") as f:
    all_meta = json.load(f)

target_subs = ["Biology", "DrivingTest", "Physics"]
missing = [
    m for m in all_meta if m["subject"] in target_subs and m["ID"] not in existing
]
print(f"Images to download: {len(missing)}")


# Download images directly from HuggingFace dataset viewer
# The images are stored at: https://huggingface.co/datasets/anvo25/vmmu/resolve/main/<image_path>
def download_one(item):
    img_id = item["ID"]
    remote_path = item["image_path"]
    url = f"https://huggingface.co/datasets/anvo25/vmmu/resolve/main/{remote_path}"
    local = os.path.join(save_dir, img_id)
    try:
        urllib.request.urlretrieve(url, local)
        return img_id, True
    except Exception as e:
        return img_id, False


downloaded = 0
errors = 0
batch_size = 100
for start in range(0, len(missing), batch_size):
    batch = missing[start : start + batch_size]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(download_one, batch))
    for img_id, ok in results:
        if ok:
            downloaded += 1
        else:
            errors += 1
    print(
        f"  Batch {start // batch_size + 1}: +{sum(1 for _, ok in results if ok)} ({downloaded}/{len(missing)})"
    )
    if downloaded >= 300:
        print("  Got enough for now")
        break

print(f"\nDownloaded: {downloaded}, Errors: {errors}")
final = Counter(x.split("_")[0] for x in os.listdir(save_dir) if x.endswith(".png"))
for k, v in sorted(final.items()):
    print(f"  {k}: {v}")
