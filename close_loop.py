import json, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))
targets = ['bio_page_96_diagram_5.04.png', 'bio_page_78_table.png',
           'bio_page_146_diagram_6.13.png', 'bio_page_212_flowchart.png']
for t in targets:
    rows = [m for m in M if os.path.basename(m['_img'] or '').lower() == t]
    print('=' * 100)
    print(f'{t}  -> {len(rows)} questions')
    for m in rows:
        g = m['ground_truth'].strip().upper()
        print(f'\n  Q[{m["_row"]}]: {m["question"]}')
        for c in 'abcd':
            print(f'    {c.upper()}) {m["option_" + c]}{"   *GT*" if c == g.lower() else ""}')
        print(f'  DESC: {m["description"][:170]}')