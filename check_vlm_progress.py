import os, json

d = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
files = [f for f in os.listdir(d) if f.endswith(".json") and f != "_state.json"]
print("VLM files: " + str(len(files)))
subjects = {}
for f in files:
    with open(os.path.join(d, f), encoding="utf-8") as fp:
        r = json.load(fp)
    s = r["subject"]
    subjects[s] = subjects.get(s, 0) + 1
for k, v in sorted(subjects.items()):
    print("  " + k + ": " + str(v))
