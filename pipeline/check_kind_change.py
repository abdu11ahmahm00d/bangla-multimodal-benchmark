import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']

print('Descriptor recoveries where the figure KIND changed — is the question still right?\n')
for r in m:
    if r.get('img_method') != 'descriptor':
        continue
    sheet = r['image_file'].strip()
    got = os.path.basename(r['img'])
    stype = r.get('visual_type', '')
    if len(strip := '') == 0:
        pass
    print(f'  {" ".join(r["sheet"].split())}  row {r["row"]}')
    print(f'    sheet name : {sheet}      (visual_type = {stype})')
    print(f'    folder file: {got}')
    print(f'    Q: {r["question"][:96]}')
    for c in 'abcd':
        print(f'       {c.upper()}) {str(r["option_" + c])[:70]}')
    print(f'    GT: {r["ground_truth"]}')
    print(f'    -> image: {r["img"]}')
    print()