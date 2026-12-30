"""Run one VLM on the Bangla and/or English Split-MM arms (VMMU section 4.4).

Input is data/manifest.jsonl in this folder. Each item is sent as
question-block text (prompts/<arm>_split.txt) plus the unchanged figure crop.
Output is checkpointed per item to results/<VLM_RUN_NAME>_<arm>.json, so an
interrupted run resumes by re-running the same command.

Backend: any OpenAI-compatible chat-completions endpoint.
  local (default)  llama.cpp at http://127.0.0.1:<VLM_PORT>/v1  (no key)
  hosted           set VLM_BASE_URL and VLM_API_KEY (OpenRouter etc.)

Environment:
  VLM_MODEL       model id sent to the endpoint (default qwen3.5-4b-hauhaucs)
  VLM_RUN_NAME    result-file stem (default: VLM_MODEL with '/' -> '_')
  VLM_PORT        local port (default 8085)
  VLM_BASE_URL    full base URL, overrides VLM_PORT (e.g. https://openrouter.ai/api/v1)
  VLM_API_KEY     bearer key for hosted endpoints (or OPENAI_API_KEY)
  VLM_THINKING    on|off (default off; local backend only)

Usage:
  py -X utf8 english_arm/run_split.py --arm both [--limit 136] [--max-tokens 256]
"""
import argparse
import base64
import json
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from extract_answer import extract  # vendored copy of eval/extract_answer.py

MODEL = os.environ.get("VLM_MODEL", "qwen3.5-4b-hauhaucs")
RUN_NAME = os.environ.get("VLM_RUN_NAME", MODEL.replace("/", "_"))
THINKING = os.environ.get("VLM_THINKING", "off") == "on"
BASE_URL = os.environ.get("VLM_BASE_URL") or (
    "http://127.0.0.1:%s/v1" % os.environ.get("VLM_PORT", "8085"))
API_KEY = os.environ.get("VLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
LOCAL = "127.0.0.1" in BASE_URL or "localhost" in BASE_URL
TIMEOUT = 300
SLEEP = float(os.environ.get("VLM_SLEEP", "0"))  # optional throttle (hosted rate limits)

PROMPTS = {
    "bn": (HERE / "prompts" / "bn_split.txt").read_text(encoding="utf-8"),
    "en": (HERE / "prompts" / "en_split.txt").read_text(encoding="utf-8"),
}


def question_block(arm_data):
    opts = arm_data["options"]
    lines = [arm_data["question"]] + ["(%s) %s" % (k, opts[k]) for k in "ABCD"]
    return "\n".join(lines) + "\n"


def compose(arm, arm_data):
    return PROMPTS[arm].replace("{question_block}", question_block(arm_data).rstrip("\n"))


def ask(prompt_text, image_path, max_tokens):
    with open(image_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    mime = "image/jpeg" if image_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    content = [
        {"type": "text", "text": prompt_text},
        {"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}},
    ]
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if LOCAL:
        # qwen3.5 spends the budget in the reasoning channel by default and
        # returns empty content; the extractor then sees nothing.
        body["chat_template_kwargs"] = {"enable_thinking": THINKING}
    req = urllib.request.Request(
        BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": "Bearer " + API_KEY} if API_KEY else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = data["choices"][0]
    msg = choice["message"]
    txt = (msg.get("content") or "").strip()
    if not txt:
        txt = (msg.get("reasoning_content") or "").strip()
    return txt, int(data.get("usage", {}).get("completion_tokens", 0) or 0), \
        choice.get("finish_reason")


def run_arm(arm, rows, max_tokens):
    out_path = HERE / "results" / ("%s_%s.json" % (RUN_NAME, arm))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    run = {}
    meta = {"model": MODEL, "arm": arm, "base_url": BASE_URL,
            "temperature": 0.0, "max_tokens": max_tokens, "thinking": THINKING,
            "prompt_file": "prompts/%s_split.txt" % arm}
    if out_path.exists():
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        run = prev.get("items", {})
        meta = prev.get("meta", meta)
    done, errors, lat = 0, 0, []
    for row in rows:
        qid = row["id"]
        if qid in run:
            continue
        t0 = time.time()
        try:
            txt, ntok, finish = ask(compose(arm, row[arm]), HERE / row["image"], max_tokens)
        except Exception as e:  # keep going; checkpoint records the failure
            run[qid] = {"pred": None, "method": None, "raw": "", "ct": 0,
                        "finish": "error:%s" % type(e).__name__,
                        "error": str(e)[:200], "secs": round(time.time() - t0, 1)}
            errors += 1
        else:
            pred, method = extract(txt)
            run[qid] = {"pred": pred, "method": method, "raw": txt[:4000],
                        "ct": ntok, "finish": finish,
                        "secs": round(time.time() - t0, 1)}
            lat.append(time.time() - t0)
        out_path.write_text(json.dumps({"meta": meta, "items": run},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
        done += 1
        rec = run[qid]
        if SLEEP > 0:
            time.sleep(SLEEP)
        print("  [%s] %s gt=%s pred=%s (%s)" %
              (arm, qid, row["ground_truth"], rec["pred"] or "-", rec["finish"]),
              flush=True)
    print("%s: %d attempted, %d errors, median %.1fs/item; %d/%d items in %s" %
          (arm, done, errors, statistics.median(lat) if lat else 0.0,
           len(run), len(rows), out_path.name), flush=True)
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["bn", "en", "both"], default="both")
    ap.add_argument("--limit", type=int, default=None, help="first N items only")
    ap.add_argument("--max-tokens", type=int, default=256)
    args = ap.parse_args()

    rows = [json.loads(line) for line in
            (HERE / "data" / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if line]
    if args.limit:
        rows = rows[:args.limit]
    arms = ["bn", "en"] if args.arm == "both" else [args.arm]
    print("model=%s run=%s endpoint=%s items=%d arms=%s max_tokens=%d temp=0" %
          (MODEL, RUN_NAME, BASE_URL, len(rows), arms, args.max_tokens), flush=True)
    for arm in arms:
        run_arm(arm, rows, args.max_tokens)
    print("score with: py -X utf8 english_arm/score.py --run %s" % RUN_NAME)


if __name__ == "__main__":
    main()
