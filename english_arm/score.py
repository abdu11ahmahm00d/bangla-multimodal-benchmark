"""Score a run_split.py result pair: Bangla vs English Split-MM, paired.

Reports per arm: n attempted, extraction rate, accuracy_all (primary),
accuracy over extracted answers; then the paired difference English-Bangla
with the four flip counts, majority-class baseline, and a 95% Wilson
interval per arm. Writes results/<run>_paired.json next to the run files.

Usage:  py -X utf8 english_arm/score.py --run <VLM_RUN_NAME> [--json]
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h) * 100, min(1.0, c + h) * 100)


def arm_stats(items, gt):
    ids = [i for i in gt if i in items]
    parsed = [i for i in ids if items[i].get("pred")]
    correct = [i for i in ids if items[i].get("pred") == gt[i]]
    correct_parsed = [i for i in parsed if items[i]["pred"] == gt[i]]
    trunc = sum(1 for i in ids if items[i].get("finish") == "length")
    return {
        "n_attempted": len(ids),
        "n_extracted": len(parsed),
        "extraction_rate_pct": round(100 * len(parsed) / len(ids), 1) if ids else 0.0,
        "n_correct": len(correct),
        "accuracy_all_pct": round(100 * len(correct) / len(ids), 2) if ids else 0.0,
        "accuracy_all_wilson95_pct": [round(x, 1) for x in wilson(len(correct), len(ids))],
        "accuracy_extracted_pct": round(100 * len(correct_parsed) / len(parsed), 2) if parsed else 0.0,
        "n_truncated_at_cap": trunc,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="VLM_RUN_NAME used with run_split.py")
    args = ap.parse_args()

    rows = [json.loads(line) for line in
            (HERE / "data" / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if line]
    gt = {r["id"]: r["ground_truth"] for r in rows}
    majority = Counter(gt.values()).most_common(1)[0]

    arms = {}
    for arm in ("bn", "en"):
        path = HERE / "results" / ("%s_%s.json" % (args.run, arm))
        if not path.exists():
            print("missing %s — run: py -X utf8 english_arm/run_split.py --arm %s" % (path, arm))
            return 1
        blob = json.loads(path.read_text(encoding="utf-8"))
        arms[arm] = (blob.get("items", {}), blob.get("meta", {}))

    stats = {arm: arm_stats(items, gt) for arm, (items, _) in arms.items()}
    both = [i for i in gt if i in arms["bn"][0] and i in arms["en"][0]]
    flips = {
        "bn_correct_en_correct": sum(1 for i in both
            if arms["bn"][0][i].get("pred") == gt[i] and arms["en"][0][i].get("pred") == gt[i]),
        "bn_correct_en_wrong": sum(1 for i in both
            if arms["bn"][0][i].get("pred") == gt[i] and arms["en"][0][i].get("pred") != gt[i]),
        "bn_wrong_en_correct": sum(1 for i in both
            if arms["bn"][0][i].get("pred") != gt[i] and arms["en"][0][i].get("pred") == gt[i]),
        "bn_wrong_en_wrong": sum(1 for i in both
            if arms["bn"][0][i].get("pred") != gt[i] and arms["en"][0][i].get("pred") != gt[i]),
    }
    bn_correct = sum(1 for i in both if arms["bn"][0][i].get("pred") == gt[i])
    en_correct = sum(1 for i in both if arms["en"][0][i].get("pred") == gt[i])
    paired = {
        "n_paired": len(both),
        "bn_accuracy_pct": round(100 * bn_correct / len(both), 2) if both else 0.0,
        "en_accuracy_pct": round(100 * en_correct / len(both), 2) if both else 0.0,
        "delta_en_minus_bn_pp": round((100 * (en_correct - bn_correct) / len(both)), 2) if both else 0.0,
        "flips": flips,
    }
    summary = {
        "run": args.run,
        "meta_bn": arms["bn"][1], "meta_en": arms["en"][1],
        "majority_class_baseline": {"label": majority[0],
            "pct": round(100 * majority[1] / len(gt), 1)},
        "arms": stats,
        "paired": paired,
    }

    print("run: %s   majority baseline: %s = %.1f%%" % (args.run, majority[0], summary["majority_class_baseline"]["pct"]))
    for arm in ("bn", "en"):
        s = stats[arm]
        print("%-3s n=%d extracted=%d (%.1f%%) acc_all=%.2f%% %s acc|parsed=%.2f%% truncated=%d"
              % (arm, s["n_attempted"], s["n_extracted"], s["extraction_rate_pct"],
                 s["accuracy_all_pct"], s["accuracy_all_wilson95_pct"],
                 s["accuracy_extracted_pct"], s["n_truncated_at_cap"]))
    p = paired
    print("paired (n=%d): BN %.2f%%  EN %.2f%%  delta %+.2f pp | both-right %d, BN-only %d, EN-only %d, both-wrong %d"
          % (p["n_paired"], p["bn_accuracy_pct"], p["en_accuracy_pct"], p["delta_en_minus_bn_pp"],
             flips["bn_correct_en_correct"], flips["bn_correct_en_wrong"],
             flips["bn_wrong_en_correct"], flips["bn_wrong_en_wrong"]))

    out = HERE / "results" / ("%s_paired.json" % args.run)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
