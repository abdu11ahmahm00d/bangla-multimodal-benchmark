import os, json

log = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_progress.txt"
corpus = r"C:\Users\YourName\Documents\3rd_paper\dataset\ocr_corpus.jsonl"

done = set()
if os.path.exists(log):
    with open(log) as f:
        for line in f:
            done.add(line.strip())
    print("Progress log: " + str(len(done)) + " images OCRed")

if os.path.exists(corpus):
    with open(corpus, encoding="utf-8") as f:
        lines = [l for l in f if l.strip()]
    print("Corpus file: " + str(len(lines)) + " records")
    if lines:
        r = json.loads(lines[0])
        print(
            "First: "
            + r["ID"][:40]
            + " | subject="
            + r["subject"]
            + " | lines="
            + str(r.get("ocr_line_count", "?"))
        )
        txt = r.get("ocr_text", "")
        print("  OCR[:200]: " + txt[:200].replace("\n", " | "))
else:
    print("No corpus file yet")
