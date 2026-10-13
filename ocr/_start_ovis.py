import base64, json, os, sys, time, io, urllib.request
sys.path.insert(0, os.getcwd())
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PORT = 8084
MODEL = r'D:\llms\vision\ovisocr2\ovisocr2-Q4_K_M.gguf'
MMPROJ = r'D:\llms\vision\ovisocr2\mmproj-ovisocr2-Q8_0.gguf'
EXE = r'C:\Users\YourName\llama-cuda-new\llama-server.exe'

# take the port if anything foreign holds it
import subprocess
try:
    import psutil
except ImportError:
    psutil = None
if psutil:
    for c in psutil.net_connections(kind='inet'):
        if c.laddr and c.laddr.port == PORT and c.status == 'LISTEN' and c.pid:
            try:
                cmd = psutil.Process(c.pid).cmdline()
                if 'llama-server' not in ' '.join(cmd):
                    print('killing foreign pid', c.pid); psutil.Process(c.pid).kill()
            except Exception:
                pass

args = [EXE, '-m', MODEL, '--mmproj', MMPROJ,
        '-ngl', '99', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
        '-c', '16384', '-n', '4096', '-np', '1',
        '--jinja', '--temp', '0', '--host', '127.0.0.1', '--port', str(PORT)]
log = os.path.join(os.environ.get('TEMP', r'C:\Windows\TEMP'), 'ovis2_stderr.log')
p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=open(log, 'wb'))
print('ovisocr2 pid', p.pid)
for i in range(60):
    time.sleep(2)
    try:
        urllib.request.urlopen('http://127.0.0.1:%d/health' % PORT, timeout=3).read()
        print('up after %ds' % ((i + 1) * 2)); break
    except Exception:
        if p.poll() is not None:
            print('DIED rc=%s' % p.returncode)
            print(open(log, encoding='utf-8', errors='replace').read()[-1500:])
            sys.exit(1)
else:
    print('timeout'); sys.exit(1)

meta = json.load(urllib.request.urlopen('http://127.0.0.1:%d/props' % PORT))
print('vision:', meta.get('modalities', {}).get('vision', '?'))