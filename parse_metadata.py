import json

data = json.load(
    open(
        r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json",
        "r",
        encoding="utf-8",
    )
)
subjects = {}
for d in data:
    s = d["subject"]
    subjects[s] = subjects.get(s, 0) + 1
print(f"Total questions: {len(data)}")
print("Subjects:")
for k, v in sorted(subjects.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")
print(
    f"\nFirst item: ID={data[0]['ID']}, subject={data[0]['subject']}, gt={data[0]['ground_truth']}"
)
print(
    f"Last item: ID={data[-1]['ID']}, subject={data[-1]['subject']}, gt={data[-1]['ground_truth']}"
)
