import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
d = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
files = sorted([f for f in os.listdir(d) if f.endswith(".json") and f != "_state.json"])

for f in files:
    with open(os.path.join(d, f), encoding="utf-8") as fp:
        r = json.load(fp)
    print("=" * 60)
    print(r["subject"] + " | ID: " + r["ID"][:40] + " | GT: " + r["ground_truth"])
    print("=" * 60)
    print("[VLM]: " + r["vlm_analysis"][:600])
    print("...[truncated]...")
    print("[OCR]: " + r["ocr_text"][:300])
    print()
