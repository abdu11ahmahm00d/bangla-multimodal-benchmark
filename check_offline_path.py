import sys, io, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

k = os.environ.get('OPENAI_API_KEY', '')
print('=== OPENAI_API_KEY shape ===')
print(f'  length : {len(k)}')
print(f'  starts : {k[:3]!r}')
real = bool(re.fullmatch(r'sk-[A-Za-z0-9_\-]{20,}', k))
print(f'  looks like a real key: {real}')
print('  (a genuine OpenAI key is sk- plus ~48 chars; 15 chars is a placeholder)')

print('\n=== can torch reach the GPU at all? ===')
import torch
print(f'  torch build      : {torch.__version__}')
print(f'  compiled with cuda: {torch.version.cuda}')
print(f'  cuda available    : {torch.cuda.is_available()}')
print('  -> the RTX 1080 is present and the driver works, but this torch build')
print('     is CPU-only, so transformers/easyocr cannot use the 8 GB of VRAM.')

print('\n=== the one offline path that does not need CUDA: RapidOCR on ONNX ===')
try:
    from rapidocr_onnxruntime import RapidOCR
    import numpy as np
    from PIL import Image
    ocr = RapidOCR()
    tests = [
        (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\05_Chem_pg_146(c).png',
         'Bangla + Latin + digits (Haber process)'),
        (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\43_Bio_Page_142_table.png',
         'Bangla table'),
    ]
    for path, what in tests:
        arr = np.array(Image.open(path).convert('RGB'))
        res, _ = ocr(arr)
        if not res:
            print(f'  {what}: NO TEXT DETECTED')
            continue
        lines = [r[1] for r in res]
        conf = sum(r[2] for r in res) / len(res)
        print(f'  {what}')
        print(f'    {len(lines)} lines, mean confidence {conf:.3f}')
        for ln in lines[:6]:
            print(f'      {ln}')
except Exception as e:
    print(f'  RapidOCR unavailable: {type(e).__name__}: {str(e)[:300]}')