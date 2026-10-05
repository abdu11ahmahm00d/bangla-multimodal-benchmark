import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
d = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\visual_verify_sample.json', encoding='utf-8'))
for i, m in enumerate(d, 1):
    print(f'--- [{i}] {m["_who"]} | {m["_file"]} | sheet={m["_sheet"]} row={m["_row"]}')
    print(f'    img : {m["_img"]}')
    print(f'    vt  : {m["visual_type"]!r}  subj={m["subject"]!r}')
    print(f'    Q   : {m["question"]}')
    for c in 'abcd':
        print(f'      {c.upper()}) {m["option_" + c]}')
    print(f'    GT  : {m["ground_truth"]}')
    print(f'    DESC: {m["description"][:200]}')
    print()