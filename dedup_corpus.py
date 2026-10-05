import json, os
from collections import Counter

cf = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"
lines = {}
with open(cf, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            lines[r["ID"]] = line

with open(cf, "w", encoding="utf-8") as f:
    for lid in sorted(lines.keys()):
        f.write(lines[lid])

recs = [json.loads(l) for l in lines.values()]
subjects = Counter(r["subject"] for r in recs)
print("Deduplicated corpus: " + str(len(recs)) + " records")
for k, v in sorted(subjects.items()):
    print("  " + k + ": " + str(v))
total_lines = sum(r.get("ocr_line_count", 0) for r in recs)
print("Total OCR lines: " + str(total_lines))
print("Avg lines per record: " + str(round(total_lines / len(recs), 1)))
