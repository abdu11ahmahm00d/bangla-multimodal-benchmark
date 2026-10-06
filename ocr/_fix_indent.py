import io
p = r'C:\Users\YourName\Documents\3rd_paper\ocr\control_bangla.py'
lines = io.open(p, encoding='utf-8').read().split('\n')

# line 187 (1-indexed) is the stray "r = {" at column 0 inside main()
assert lines[186].strip() == 'r = {', repr(lines[186])
lines[186] = '        r = {'

# 'recall_pct' is a leftover from an earlier draft that computed token_f1/100,
# which is not a recall. drop it.
out = []
for ln in lines:
    if "'recall_pct': round(100 * token_f1(truth, hyp) / 100, 2)," in ln:
        continue
    out.append(ln)

io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('fixed indent on line 187, dropped stale recall_pct key')