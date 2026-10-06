import os, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.chdir(r'C:\Users\YourName\Documents\3rd_paper')


def sz(p):
    t = n = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            t += os.path.getsize(os.path.join(dp, f))
            n += 1
    return n, t / 1048576


for d in ('formats/integrated_mm', 'formats/text_in_image_mm',
          'formats/text_only'):
    n, m = sz(d)
    print(f'  {d:<30} {n:>5} files  {m:7.1f} MB')

mf = os.path.getsize('formats/manifest.json')
print(f'  {"formats/manifest.json":<30}     1 file   {mf/1048576:7.1f} MB')

import shutil
t, u, f = shutil.disk_usage('C:\\')
print(f'\n  disk free after generation: {f/1048576/1024:.2f} GB')