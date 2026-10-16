import io, json, os, subprocess, sys, time

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
LOG = os.path.join(r'C:\Windows\TEMP\opencode',
                   os.environ.get('VLM_RUN_NAME', 'run') + '.log')
ERR = os.path.join(r'C:\Windows\TEMP\opencode',
                   os.environ.get('VLM_RUN_NAME', 'run') + '.err')
TARGET = int(sys.argv[1])
DEADLINE = time.time() + float(sys.argv[2])
MAXTOK    = int(sys.argv[3]) if len(sys.argv) > 3 else 256
PER_CHILD = int(sys.argv[4]) if len(sys.argv) > 4 else 60

def done():
    rid = os.environ.get('VLM_RUN_NAME') or os.environ.get('VLM_MODEL') or 'run'
    p = os.path.join(ROOT, 'eval', rid + '.json')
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
             os.path.join(ROOT, 'eval', 'pilot_format.py'), str(TARGET), str(MAXTOK), str(PER_CHILD)],
            cwd=ROOT, stdout=lf, stderr=ef)
    restarts += 1
    before = done()
    time.sleep(45)
    # the child gets killed by the OS periodically; loop and resume from checkpoint
    if done() == before and restarts > 40:
        break

print('reached %d / %d after %d launches' % (done(), TARGET, restarts))