"""Re-apply the answer extractor to stored raw text of a run_split.py result pair.

The raw response is checkpointed per item, so a change to extract_answer.py can
be applied without re-running the models. Updates pred/method in place for
results/<run>_bn.json and results/<run>_en.json.

Usage:  py -X utf8 english_arm/reextract.py --run <VLM_RUN_NAME>
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from extract_answer import extract  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    args = ap.parse_args()
    for arm in ("bn", "en"):
        path = HERE / "results" / ("%s_%s.json" % (args.run, arm))
        if not path.exists():
            print("missing %s" % path)
            return 1
        blob = json.loads(path.read_text(encoding="utf-8"))
        items = blob.get("items", {})
        changed = extracted = errors = 0
        for rec in items.values():
            if str(rec.get("finish", "")).startswith("error:"):
                errors += 1
                continue
            old = rec.get("pred")
            pred, method = extract(rec.get("raw"))
            rec["pred"], rec["method"] = pred, method
            if pred:
                extracted += 1
            if pred != old:
                changed += 1
        path.write_text(json.dumps(blob, ensure_ascii=False, indent=1), encoding="utf-8")
        print("%s: n=%d extracted=%d (%.1f%%) changed=%d errors=%d"
              % (arm, len(items), extracted, 100.0 * extracted / len(items) if items else 0.0,
                 changed, errors))
    return 0


if __name__ == "__main__":
    sys.exit(main())
