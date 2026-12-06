"""Build the English Split-MM arm data package (VMMU section 4.4 replication).

Sources (read-only, resolved relative to the repository root):
  pipeline/out/master.json      Bangla question, options A-D, ground truth
  ocr/english_136.json          English question/options, translator model
  formats_en/manifest_en.json   136-id join key (ground-truth cross-check)
  data/ocr136/manifest.json     bundled figure crops with sha256

Outputs (this folder):
  images/<id>.<ext>             byte-identical copies of the data/ocr136 crops
  data/manifest.jsonl           one row per id: bn + en text, image, sha256, GT
  data/bn/<id>.txt              Bangla question block (question + options)
  data/en/<id>.txt              English question block (question + options)
  data/checks.json              build-time verification results

Run:  py -X utf8 english_arm/build_data.py [--root <repo root>]
"""
import argparse
import collections
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def question_block(question, options):
    lines = [question] + ["(%s) %s" % (k, options[k]) for k in "ABCD"]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parent),
                    help="repository root (default: parent of this folder)")
    args = ap.parse_args()
    root = Path(args.root)

    master = {r["id"]: r for r in load_json(root / "pipeline/out/master.json")["records"]}
    english = load_json(root / "ocr/english_136.json")
    manifest_en = load_json(root / "formats_en/manifest_en.json")
    img_manifest = load_json(root / "data/ocr136/manifest.json")
    en_by_id = {r["id"]: r for r in manifest_en}

    ids = sorted(english)
    checks = {
        "n_ids": len(ids),
        "all_in_master": all(i in master for i in ids),
        "all_in_image_bundle": all(i in img_manifest for i in ids),
        "gt_mismatches_master_vs_manifest_en": [
            i for i in ids
            if en_by_id.get(i, {}).get("ground_truth") != master.get(i, {}).get("ground_truth")],
        "empty_bangla": [],
        "empty_english": [],
        "hash_mismatches": [],
        "translator_models": dict(collections.Counter(
            english[i].get("model") for i in ids)),
        "subjects": dict(collections.Counter(master[i]["subject"] for i in ids)),
        "visual_types": dict(collections.Counter(master[i]["visual_type"] for i in ids)),
        "ground_truth_distribution": dict(collections.Counter(
            master[i]["ground_truth"] for i in ids)),
        "has_bangla_letter_in_english": [i for i in ids if english[i].get("has_bangla")],
    }

    img_dir = HERE / "images"
    bn_dir = HERE / "data" / "bn"
    en_dir = HERE / "data" / "en"
    for d in (img_dir, bn_dir, en_dir):
        d.mkdir(parents=True, exist_ok=True)

    rows = []
    for qid in ids:
        bn_rec, en_rec = master[qid], english[qid]
        bn_opts = {k: bn_rec.get("option_" + k.lower(), "") for k in "ABCD"}
        en_opts = {k: en_rec["options_en"].get(k, "") for k in "ABCD"}
        if not bn_rec["question"].strip() or any(not v.strip() for v in bn_opts.values()):
            checks["empty_bangla"].append(qid)
        if not en_rec["question_en"].strip() or any(not v.strip() for v in en_opts.values()):
            checks["empty_english"].append(qid)

        src = root / "data/ocr136" / img_manifest[qid]["file"]
        digest = sha256(src)
        if digest != img_manifest[qid]["sha256"]:
            checks["hash_mismatches"].append(qid)
        dst = img_dir / img_manifest[qid]["file"]
        if not dst.exists() or sha256(dst) != digest:
            shutil.copyfile(src, dst)

        (bn_dir / (qid + ".txt")).write_text(
            question_block(bn_rec["question"], bn_opts), encoding="utf-8")
        (en_dir / (qid + ".txt")).write_text(
            question_block(en_rec["question_en"], en_opts), encoding="utf-8")

        rows.append({
            "id": qid,
            "subject": bn_rec["subject"],
            "visual_type": bn_rec["visual_type"],
            "ground_truth": bn_rec["ground_truth"],
            "image": "images/" + img_manifest[qid]["file"],
            "image_sha256": digest,
            "bn": {"question": bn_rec["question"], "options": bn_opts},
            "en": {"question": en_rec["question_en"], "options": en_opts,
                   "translator_model": en_rec.get("model"),
                   "has_bangla_letter": bool(en_rec.get("has_bangla"))},
        })

    with open(HERE / "data" / "manifest.jsonl", "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    (HERE / "data" / "checks.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    problems = (checks["gt_mismatches_master_vs_manifest_en"] + checks["empty_bangla"]
                + checks["empty_english"] + checks["hash_mismatches"])
    print("ids: %d   subjects: %s" % (len(rows), checks["subjects"]))
    print("visual types: %s" % checks["visual_types"])
    print("ground truth: %s" % checks["ground_truth_distribution"])
    print("translators: %s" % checks["translator_models"])
    if problems or not checks["all_in_master"] or not checks["all_in_image_bundle"]:
        print("BUILD CHECKS FAILED: %s" % problems, file=sys.stderr)
        return 1
    print("checks passed: GT agreement 136/136, no empty items, all image hashes match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
