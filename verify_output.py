import json

with open(
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json",
    encoding="utf-8",
) as f:
    data = json.load(f)
print("Questions: " + str(len(data)))
ids = [d["id"] for d in data]
imgs = [d.get("image", "") for d in data]
gts = [d["ground_truth"] for d in data]
print("IDs: " + str(ids))
print("Images: " + str(imgs))
print("GTruth: " + str(gts))
# File size
import os

fp = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json"
print("File size: " + str(os.path.getsize(fp)) + " bytes")
