"""Parallel ranged downloader for GGUF weights from HuggingFace (stdlib only).

Usage:
  py english_arm/tools/fetch_gguf.py --dest D:/llms/vision/<name> repo/file repo/file ...

Skips files that already match the remote size. Each file is fetched in
parallel ranges and written to a .part file, then renamed.
"""
import argparse
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TOKEN = ""  # public repos; a non-browser UA avoids CDN 401 on parallel ranges
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) fetch_gguf/1.0"
CHUNK = 8 * 1024 * 1024
CONN = 4


def head_size(url):
    req = urllib.request.Request(url, method="HEAD")
    req.add_header("User-Agent", UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"])


def get_range(url, start, end, out_fh, lock, counter, total):
    for attempt in range(6):
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", UA)
            req.add_header("Range", "bytes=%d-%d" % (start, end))
            with urllib.request.urlopen(req, timeout=120) as r:
                while True:
                    buf = r.read(1 << 20)
                    if not buf:
                        break
                    with lock:
                        out_fh.seek(start)
                        out_fh.write(buf)
                        start += len(buf)
                        counter[0] += len(buf)
            return
        except Exception as e:
            if attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))


def download(repo, fn, dest):
    url = "https://huggingface.co/%s/resolve/main/%s" % (repo, fn)
    out = os.path.join(dest, fn)
    size = head_size(url)
    if os.path.exists(out) and os.path.getsize(out) == size:
        print("[skip] %s %d MB present" % (fn, size // 10 ** 6), flush=True)
        return
    part = out + ".part"
    print("[get ] %s  %s  %.2f GB" % (repo, fn, size / 1e9), flush=True)
    with open(part, "wb") as fh:
        fh.truncate(size)
    ranges = []
    pos = 0
    while pos < size:
        end = min(pos + CHUNK - 1, size - 1)
        ranges.append((pos, end))
        pos = end + 1
    lock = threading.Lock()
    counter = [0]
    t0 = time.time()
    with open(part, "r+b") as fh:
        with ThreadPoolExecutor(max_workers=CONN) as ex:
            futs = [ex.submit(get_range, url, a, b, fh, lock, counter, size)
                    for a, b in ranges]
            last = 0
            while any(not f.done() for f in futs):
                time.sleep(10)
                if counter[0] - last > 100 * 1024 * 1024:
                    el = time.time() - t0
                    print("       %.0f%%  %.1f MB/s" % (100.0 * counter[0] / size,
                                                       counter[0] / el / 1e6), flush=True)
                    last = counter[0]
            for f in futs:
                f.result()
    os.replace(part, out)
    el = time.time() - t0
    print("[done] %s  %.2f GB in %.0fs (%.1f MB/s)" %
          (fn, os.path.getsize(out) / 1e9, el, os.path.getsize(out) / el / 1e6), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True)
    ap.add_argument("jobs", nargs="+", help="repo/file")
    args = ap.parse_args()
    os.makedirs(args.dest, exist_ok=True)
    ok = True
    for job in args.jobs:
        repo, fn = job.split("/", 1)
        try:
            download(repo, fn, args.dest)
        except Exception as e:
            ok = False
            import traceback
            print("[FAIL] %s: %s: %s" % (job, type(e).__name__, e), flush=True)
            traceback.print_exc()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
