import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
d = r"C:\Users\YourName\Documents\3rd_paper\dataset\vlm_analysis"
files = sorted([f for f in os.listdir(d) if f.endswith(".json") and f != "_state.json"])
print("VLM analyses: " + str(len(files)))
subjects = {}
for f in files:
    with open(os.path.join(d, f), encoding="utf-8") as fp:
        r = json.load(fp)
    s = r["subject"]
    subjects[s] = subjects.get(s, 0) + 1
    if subjects[s] <= 1:
        pid = r["ID"][:30]
        print("  " + s + ": " + pid + " GT=" + r["ground_truth"])
print("\nBy subject:")
for k, v in sorted(subjects.items()):
    print("  " + k + ": " + str(v))
