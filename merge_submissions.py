"""
Merge multiple XLSX+images submissions into one clean JSON dataset.

Usage:
    python merge_submissions.py --input submission1.xlsx submission2.xlsx --images-dir submission1/images submission2/images

Or put everything in submissions/ folder and run:
    python merge_submissions.py
"""

import sys, io, os, json, shutil

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import load_workbook

BASE_DIR = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline"
SUBMISSIONS_DIR = os.path.join(BASE_DIR, "submissions")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
OUTPUT_IMAGES = os.path.join(OUTPUT_DIR, "images")
os.makedirs(OUTPUT_IMAGES, exist_ok=True)


def extract_question(row):
    """Extract question data from an XLSX row."""
    return {
        "subject": str(row.get("subject", "")).strip(),
        "visual_type": str(row.get("visual_type", "")).strip(),
        "question": {"bn": str(row.get("question", "")).strip()},
        "options": {
            "A": str(row.get("option_a", "")).strip(),
            "B": str(row.get("option_b", "")).strip(),
            "C": str(row.get("option_c", "")).strip(),
            "D": str(row.get("option_d", "")).strip(),
        },
        "ground_truth": str(row.get("ground_truth", "")).strip().upper(),
        "description": {"bn": str(row.get("description", "")).strip()},
        "image_file": str(row.get("image_file", "")).strip(),
    }


def process_xlsx(xlsx_path, images_path, contributor_name, start_id):
    """Process one XLSX file and return list of question dicts."""
    wb = load_workbook(xlsx_path, data_only=True)
    ws = wb.active
    headers = [cell.value for cell in ws[1]]

    questions = []
    errors = []
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not any(row):
            continue
        row_dict = {
            headers[i]: (row[i] if i < len(row) else "") for i in range(len(headers))
        }
        q = extract_question(row_dict)

        # Validate
        if not q["question"]["bn"]:
            errors.append(f"  Row {row_idx}: empty question")
            continue
        if q["ground_truth"] not in "ABCD":
            errors.append(
                f"  Row {row_idx}: invalid ground_truth '{q['ground_truth']}'"
            )
            continue

        # Handle image
        global_id = f"Bangla_{start_id + len(questions):04d}"
        if q["image_file"]:
            src = os.path.join(images_path, q["image_file"])
            if os.path.exists(src):
                dst_name = f"{global_id}.png"
                shutil.copy2(src, os.path.join(OUTPUT_IMAGES, dst_name))
                q["image"] = f"images/{dst_name}"
            else:
                errors.append(f"  Row {row_idx}: image not found '{q['image_file']}'")
                q["image"] = ""
        else:
            q["image"] = ""

        del q["image_file"]
        q["id"] = global_id
        q["class"] = "9-10"
        q["source"] = "NCTB " + q["subject"] + " Class 9-10 (Bangla)"
        q["source_file"] = os.path.basename(xlsx_path)
        questions.append(q)

    if errors:
        print(f"  Warnings for {contributor_name}:")
        for e in errors:
            print(e)

    return questions


def main():
    print("=" * 65)
    print("Dataset Merge Tool")
    print("=" * 65)

    # Scan submissions folder — look for xlsx in subdirectories
    all_xlsx = []
    for entry in os.listdir(SUBMISSIONS_DIR):
        entry_path = os.path.join(SUBMISSIONS_DIR, entry)
        if os.path.isdir(entry_path):
            for f in os.listdir(entry_path):
                if f.endswith(".xlsx"):
                    all_xlsx.append((entry, os.path.join(entry_path, f)))
        elif entry.endswith(".xlsx"):
            all_xlsx.append((entry.replace(".xlsx", ""), entry_path))

    if not all_xlsx:
        print(f"\nNo XLSX files found in {SUBMISSIONS_DIR}")
        print("Place each contributor's XLSX + images/ folder inside submissions/")
        return

    all_questions = []
    global_id = 1

    for contributor, xlsx_path in sorted(all_xlsx):
        images_path = os.path.join(SUBMISSIONS_DIR, contributor, "images")

        print(f"\nProcessing: {contributor}")
        print(f"  XLSX: {os.path.basename(xlsx_path)}")
        print(f"  Images path: {images_path} (exists: {os.path.isdir(images_path)})")

        qs = process_xlsx(xlsx_path, images_path, contributor, global_id)
        print(f"  Questions extracted: {len(qs)}")
        all_questions.extend(qs)
        global_id += len(qs)

    # Write merged JSON
    merged_path = os.path.join(OUTPUT_DIR, "full_merged.json")
    with open(merged_path, "w", encoding="utf-8") as f:
        json.dump(all_questions, f, indent=2, ensure_ascii=False)

    print(f"\n{'=' * 65}")
    print(f"MERGE COMPLETE")
    print(f"  Total questions: {len(all_questions)}")
    print(f"  Output JSON: {merged_path}")
    print(f"  Output images: {OUTPUT_IMAGES}")

    # Stats
    subjects = {}
    visual_types = {}
    for q in all_questions:
        subjects[q["subject"]] = subjects.get(q["subject"], 0) + 1
        visual_types[q["visual_type"]] = visual_types.get(q["visual_type"], 0) + 1
    print(f"\n  By subject: {subjects}")
    print(f"  By visual type: {visual_types}")
    print(f"  Sources: {set(q['source_file'] for q in all_questions)}")


if __name__ == "__main__":
    main()
