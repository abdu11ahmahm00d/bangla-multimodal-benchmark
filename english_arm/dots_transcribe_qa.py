"""Two-stage dots.ocr diagnostic: OCR the page render, then answer the MCQ from that transcript.

Not a Split-MM row: input is the 1000 px integrated page render (dots.ocr's canonical
input), and stage two is text-only. Usage:
  py -X utf8 english_arm/dots_transcribe_qa.py --run dotsocr2stage --arm both [--limit N]
"""
import argparse
import base64
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from extract_answer import extract

URL = "http://127.0.0.1:8085/v1/chat/completions"
OCR_PROMPT = "Use OCR mode to extract the text from the image."
PROMPTS = {a: (HERE / "prompts" / ("%s_split.txt" % a)).read_text(encoding="utf-8")
           for a in ("bn", "en")}
PAGE_DIR = {"bn": ROOT / "formats" / "integrated_mm",
            "en": ROOT / "formats_en" / "integrated_mm"}


def post(content, max_tokens):
    body = {"model": "dots.ocr",
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.0, "max_tokens": max_tokens, "stream": False}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = data["choices"][0]
    txt = (choice["message"].get("content") or "").strip()
    return txt, int(data.get("usage", {}).get("completion_tokens", 0) or 0), \
        choice.get("finish_reason")


def question_block(ad):
    opts = ad["options"]
    return "\n".join([ad["question"]] + ["(%s) %s" % (k, opts[k]) for k in "ABCD"])


def ocr_page(path):
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return post([{"type": "image_url",
                  "image_url": {"url": "data:image/png;base64," + b64}},
                 {"type": "text", "text": OCR_PROMPT}], 2048)


def answer_from(arm, ad, transcript):
    prompt = PROMPTS[arm].replace("{question_block}", question_block(ad))
    prompt += "\n\nText read from the figure by a separate OCR pass:\n" + transcript + "\n"
    return post([{"type": "text", "text": prompt}], 256)


def run_arm(arm, rows, name):
    out = HERE / "results" / ("%s_%s.json" % (name, arm))
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = {"model": "dots.ocr", "arm": arm, "stage": "ocr-page then qa-text",
            "page_dir": str(PAGE_DIR[arm]), "temperature": 0.0,
            "max_tokens": {"ocr": 2048, "qa": 256},
            "note": "transcription-arm diagnostic, not Split-MM"}
    items = {}
    if out.exists():
        prev = json.loads(out.read_text(encoding="utf-8"))
        items = prev.get("items", {})
        meta = prev.get("meta", meta)
    todo = [r for r in rows if r["id"] not in items]
    print("%s: %d todo, %d cached" % (arm, len(todo), len(items)), flush=True)
    lat = []
    for row in todo:
        qid = row["id"]
        t0 = time.time()
        page = PAGE_DIR[arm] / (qid + ".png")
        try:
            transcript, octok, ofin = ocr_page(page)
        except Exception as exc:
            items[qid] = {"pred": None, "method": None, "raw": "", "ct": 0,
                          "finish": "ocr-error:%s" % type(exc).__name__, "ocr": "",
                          "error": str(exc)[:200], "secs": round(time.time() - t0, 1)}
            print("  [%s] %s OCR FAILED" % (arm, qid), flush=True)
            out.write_text(json.dumps({"meta": meta, "items": items},
                                      ensure_ascii=False, indent=1), encoding="utf-8")
            continue
        try:
            txt, ct, fin = answer_from(arm, row[arm], transcript)
            pred, method = extract(txt)
            items[qid] = {"pred": pred, "method": method, "raw": txt[:4000],
                          "ct": ct, "finish": fin, "ocr": transcript[:4000],
                          "ocr_ct": octok, "ocr_finish": ofin,
                          "secs": round(time.time() - t0, 1)}
            lat.append(time.time() - t0)
        except Exception as exc:
            items[qid] = {"pred": None, "method": None, "raw": "", "ct": 0,
                          "finish": "qa-error:%s" % type(exc).__name__,
                          "ocr": transcript[:4000], "error": str(exc)[:200],
                          "secs": round(time.time() - t0, 1)}
        out.write_text(json.dumps({"meta": meta, "items": items},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        rec = items[qid]
        print("  [%s] %s gt=%s pred=%s ocr=%dtok (%s)" %
              (arm, qid, row["ground_truth"], rec["pred"] or "-",
               rec.get("ocr_ct", 0), rec["finish"]), flush=True)
    print("%s: %d items, median %.1fs/item, %d/%d in %s" %
          (arm, len(items), statistics.median(lat) if lat else 0.0,
           len(items), len(rows), out.name), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["bn", "en", "both"], default="both")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--run", default="dotsocr2stage")
    args = ap.parse_args()
    rows = [json.loads(line) for line in
            (HERE / "data" / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
            if line]
    if args.limit:
        rows = rows[:args.limit]
    arms = ["bn", "en"] if args.arm == "both" else [args.arm]
    print("run=%s items=%d arms=%s" % (args.run, len(rows), arms), flush=True)
    for arm in arms:
        run_arm(arm, rows, args.run)


if __name__ == "__main__":
    main()