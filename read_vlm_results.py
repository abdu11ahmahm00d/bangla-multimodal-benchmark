import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

d = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
for f in sorted(os.listdir(d)):
    if not f.endswith(".json"):
        continue
    with open(os.path.join(d, f), encoding="utf-8") as fp:
        r = json.load(fp)
    subj = f.replace(".json", "")
    print("=== " + subj + " (GT=" + r["ground_truth"] + ") ===")
    print("VLM Analysis:")
    print(r["vlm_analysis"][:800])
    print("---")
    print("OCR text:")
    print(r["ocr_text"][:500])
    print()
