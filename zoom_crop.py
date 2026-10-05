import sys, io, os
from PIL import Image
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Meem\images\BGS_Page_27.jpg'
OUT = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\zoom'
os.makedirs(OUT, exist_ok=True)

im = Image.open(SRC)
print('size:', im.size, 'mode:', im.mode)
W, H = im.size

# 3x upscale of the whole figure for legibility
im.resize((W * 3, H * 3), Image.LANCZOS).save(os.path.join(OUT, 'full_x3.png'))

# quadrant crops at 5x: A is bottom-centre, B top-right, C left, D top-centre
crops = {
    'A_bottom_center': (0.25, 0.60, 0.70, 1.00),
    'B_top_right':    (0.55, 0.00, 1.00, 0.45),
    'C_left':         (0.00, 0.10, 0.45, 0.60),
    'D_top_center':   (0.25, 0.00, 0.75, 0.45),
    'centre_sun':     (0.30, 0.30, 0.75, 0.85),
}
for name, box in crops.items():
    c = im.crop((int(box[0]*W), int(box[1]*H), int(box[2]*W), int(box[3]*H)))
    c = c.resize((c.width * 5, c.height * 5), Image.LANCZOS)
    p = os.path.join(OUT, name + '.png')
    c.save(p)
    print(f'  {name}: crop {c.size} -> {p}')

# also the equinox figure Meem used for rows 21 & 22
src2 = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Meem\images\BGS_Page_37.jpg'
im2 = Image.open(src2)
print('\nBGS_Page_37 size:', im2.size)
im2.resize((im2.width*2, im2.height*2), Image.LANCZOS).save(os.path.join(OUT, 'equinox_x2.png'))
# left half + right half of the equinox figure at 3x
for nm, bx in {'eq_left': (0.0, 0.15, 0.55, 0.75), 'eq_right': (0.45, 0.15, 1.0, 0.75)}.items():
    c = im2.crop((int(bx[0]*im2.width), int(bx[1]*im2.height), int(bx[2]*im2.width), int(bx[3]*im2.height)))
    c = c.resize((c.width*3, c.height*3), Image.LANCZOS)
    c.save(os.path.join(OUT, nm + '.png'))
    print(f'  {nm}: {c.size}')