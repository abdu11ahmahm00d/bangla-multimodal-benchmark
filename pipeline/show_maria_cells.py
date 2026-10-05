import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
q = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\pipeline\out\quarantine.json',
                   encoding='utf-8'))['records']
for r in q:
    if r['who'] == 'Maria' and r['row'] in (288, 87, 151, 129):
        print('---', r['sheet'], 'row', r['row'], r['quarantine'])
        print('   Q:', r['question'][:84])
        for c in 'abcd':
            print('   ', c.upper() + ')', r['option_' + c])
        print('   GT:', r['ground_truth'], ' img:', repr(r['image_file']))
        print('   detail:', r.get('detail'))