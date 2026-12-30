"""Delete error records from a run's checkpoint files so run_split.py retries them.

Usage:  py -X utf8 english_arm/retry_errors.py --run <VLM_RUN_NAME>
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    args = ap.parse_args()
    for arm in ("bn", "en"):
        path = HERE / "results" / ("%s_%s.json" % (args.run, arm))
        if not path.exists():
            continue
        blob = json.loads(path.read_text(encoding="utf-8"))
        items = blob.get("items", {})
        bad = [k for k, v in items.items() if str(v.get("finish", "")).startswith("error:")]
        for k in bad:
            del items[k]
        if bad:
            path.write_text(json.dumps(blob, ensure_ascii=False, indent=1), encoding="utf-8")
        print("%s: removed %d error records, %d remain" % (arm, len(bad), len(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
