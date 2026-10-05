import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

corpus = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"

with open(meta_path, encoding="utf-8") as f:
    all_meta = json.load(f)

# Analyze subject distribution of OCRed vs total
ocred_ids = set()
subjects_ocred = {}
with open(corpus, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            ocred_ids.add(r["ID"])
            s = r["subject"]
            subjects_ocred[s] = subjects_ocred.get(s, 0) + 1

subjects_total = {}
for m in all_meta:
    s = m["subject"]
    subjects_total[s] = subjects_total.get(s, 0) + 1

print("=== Subject Coverage ===")
for s in sorted(subjects_total.keys()):
    pct = subjects_ocred.get(s, 0) / subjects_total[s] * 100
    print(
        f"  {s:15s}: {subjects_ocred.get(s, 0):4d} / {subjects_total[s]:4d} ({pct:.0f}%)"
    )
print(
    f"  {'TOTAL':15s}: {len(ocred_ids):4d} / {len(all_meta):4d} ({len(ocred_ids) / len(all_meta) * 100:.0f}%)"
)

# Show some sample OCR content for each subject
print("\n=== Sample Questions (1 per subject) ===")
seen_subjects = set()
with open(corpus, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            s = r["subject"]
            if s not in seen_subjects:
                seen_subjects.add(s)
                print(f"\n--- {s} (GT={r['ground_truth']}) ---")
                print(f"  Prompt: {r['vn_prompt'][:100]}")
                print(f"  OCR[-300:]: ...{r['ocr_text'][-300:]}")
