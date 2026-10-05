import os, sys, io
from PIL import Image
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

cands = [
    r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Maria\images\physics_page_129.png',
    r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Maria\images\physics_page_129_1.png',
    r'C:\Users\YourName\Documents\3rd_paper\issue-showcase\assets\issues\Maria_physics_page_129.png',
]
for p in cands:
    print('=' * 78)
    print(os.path.basename(p), '| exists:', os.path.exists(p))
    if not os.path.exists(p):
        continue
    with Image.open(p) as im:
        w, h = im.size
        print(f'   size {w} x {h}   mode={im.mode}   aspect(w/h)={w/h:.2f}')
        info = dict(im.info)
        print('   info keys:', list(info)[:8])
        if 'Orientation' in info:
            print('   EXIF Orientation:', info['Orientation'])
    print(f'   bytes: {os.path.getsize(p):,}')

print()
print('=' * 78)
print('WHAT THE PNG ACTUALLY CONTAINS — non-white bounding box')
print('=' * 78)
for p in cands:
    if not os.path.exists(p):
        continue
    with Image.open(p).convert('L') as im:
        w, h = im.size
        px = im.load()
        minx, miny, maxx, maxy = w, h, -1, -1
        ink = 0
        for y in range(h):
            for x in range(w):
                if px[x, y] < 235:
                    ink += 1
                    if x < minx: minx = x
                    if x > maxx: maxx = x
                    if y < miny: miny = y
                    if y > maxy: maxy = y
    frac = ink / (w * h)
    print(f'  {os.path.basename(p)}')
    print(f'    canvas   {w} x {h}')
    print(f'    ink box  {maxx-minx+1 if maxx>=0 else 0} x {maxy-miny+1 if maxy>=0 else 0}'
          f'   starting at ({minx},{miny})')
    print(f'    ink      {frac*100:.1f}% of the canvas')