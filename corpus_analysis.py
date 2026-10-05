import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

corpus_path = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
meta_path = r"C:\Users\YourName\Documents\3rd_paper\VMMU\dataset\metadata\full_vqa.json"
vlm_dir = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"

# Load metadata
with open(meta_path, encoding="utf-8") as f:
    all_meta = json.load(f)

# Group by subject
from collections import defaultdict

records = defaultdict(list)
with open(corpus_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            records[r["subject"]].append(r)

# Load VLM analyses
vlm_records = {}
for f in os.listdir(vlm_dir):
    if f.endswith(".json") and f != "_state.json":
        with open(os.path.join(vlm_dir, f), encoding="utf-8") as fp:
            r = json.load(fp)
            vlm_records[r["ID"]] = r

print("=" * 70)
print("VMMU CORPUS ANALYSIS: OCR + VLM")
print("=" * 70)

# 1. Corpus statistics
print("\n--- CORPUS STATISTICS ---")
total_ocr = sum(len(v) for v in records.values())
print(f"OCR corpus: {total_ocr} records")

# 2. OCR line count distribution by subject
print("\n--- OCR LINE COUNTS (avg per subject) ---")
for s, recs in sorted(records.items()):
    line_counts = [r.get("ocr_line_count", 0) for r in recs]
    avg = sum(line_counts) / len(line_counts) if line_counts else 0
    print(
        f"  {s:15s}: avg={avg:.1f} lines  range={min(line_counts)}-{max(line_counts)}"
    )

# 3. Ground truth distribution
print("\n--- GROUND TRUTH DISTRIBUTION ---")
gt_dist = defaultdict(lambda: defaultdict(int))
for s, recs in sorted(records.items()):
    for r in recs:
        gt = r.get("ground_truth", "")
        gt_dist[s][gt] += 1
for s, dist in sorted(gt_dist.items()):
    total = sum(dist.values())
    print(f"  {s:15s}: {', '.join(f'{k}={v}' for k, v in sorted(dist.items()))}")

# 4. VLM vs OCR comparison
print("\n--- VLM VS OCR COMPARISON ---")
for img_id, vlm in sorted(vlm_records.items()):
    subj = vlm["subject"]
    gt = vlm["ground_truth"]
    vlm_len = len(vlm.get("vlm_analysis", ""))

    # Find OCR record
    ocr_text = ""
    ocr_lines = 0
    for s, recs in records.items():
        for r in recs:
            if r["ID"] == img_id:
                ocr_text = r.get("ocr_text", "")
                ocr_lines = r.get("ocr_line_count", 0)
                break

    # Summarize what VLM captures that OCR misses
    vlm_short = vlm.get("vlm_analysis", "")[:200].replace("\n", " | ")
    ocr_short = ocr_text[:200].replace("\n", " | ")

    print(f"\n  [{subj}] GT={gt}")
    print(f"  OCR ({ocr_lines}ln): {ocr_short}")
    print(f"  VLM ({vlm_len}ch): {vlm_short}")

# 5. OCR quality assessment
print("\n\n--- OCR QUALITY FLAGS ---")
# Check for garbled characters common in bad OCR
garbled_patterns = ["[", "]", "|", "_", "—"]
garbled_count = 0
for s, recs in sorted(records.items()):
    for r in recs:
        text = r.get("ocr_text", "")
        # Check ratio of non-alphanumeric chars
        total_chars = len(text)
        if total_chars > 0:
            bad_chars = sum(1 for c in text if c in garbled_patterns)
            if bad_chars > total_chars * 0.1:
                garbled_count += 1

print(
    f"Heavily garbled OCR texts: {garbled_count}/{total_ocr} ({garbled_count / total_ocr * 100:.1f}%)"
)
print(f"Clean OCR texts: {total_ocr - garbled_count}/{total_ocr}")

print("\n" + "=" * 70)
print("Analysis complete.")
