import sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from datasets import load_dataset

ds = load_dataset("anvo25/vmmu", split="full_vqa", streaming=True)
count = 0
subjects = {}
for i, row in enumerate(ds):
    sbj = row["subject"]
    subjects[sbj] = subjects.get(sbj, 0) + 1
    count += 1
    if i == 0:
        print("=== First sample ===")
        print(f"ID: {row['ID']}")
        print(f"Subject: {sbj}")
        print(f"GT: {row['ground_truth']}")
        print(f"VN prompt: {row['vn_prompt']}")
        print(f"EN prompt: {row['en_prompt']}")
        print(f"Multiple Q: {row['multiple_question']}")
        print(f"Image path: {row['image_path']}")

print(f"\n=== Total: {count} questions ===")
print(f"=== Subjects: ===")
for k, v in sorted(subjects.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")
