import io, json, os, subprocess, sys, time

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
LOG = r'C:\Windows\TEMP\opencode\pilot200.log'
ERR = r'C:\Windows\TEMP\opencode\pilot200.err'
TARGET = int(sys.argv[1])
DEADLINE = time.time() + float(sys.argv[2])

def done():
    p = os.path.join(ROOT, 'eval', 'pilot_run.json')
    if not os.path.exists(p):
        return 0
    try:
        return len(json.load(open(p, encoding='utf-8')))
    except Exception:
        return 0

restarts = 0
while done() < TARGET and time.time() < DEADLINE:
    with open(LOG, 'a', encoding='utf-8') as lf, open(ERR, 'a', encoding='utf-8') as ef:
        subprocess.Popen(
            [sys.executable, '-X', 'utf8', '-u',
             os.path.join(ROOT, 'eval', 'pilot_format.py'), str(TARGET), '256', '60'],
            cwd=ROOT, stdout=lf, stderr=ef)
    restarts += 1
    before = done()
    time.sleep(45)
    # the child gets killed by the OS periodically; loop and resume from checkpoint
    if done() == before and restarts > 40:
        break

print('reached %d / %d after %d launches' % (done(), TARGET, restarts))