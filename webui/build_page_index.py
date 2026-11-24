"""Build webui/page_index.json from formats/manifest.json.

Maps each benchmark sample id to the printed page it was cropped from, so the
UI can tell a reader where a page image came from. The page is taken from the
collector's source filename (e.g. Chem_pg_149.png), never from OCR.

Run with:  python webui/build_page_index.py
"""

import json
import re
from pathlib import Path

WEBUI_DIR = Path(__file__).resolve().parent
ROOT = WEBUI_DIR.parent
MANIFEST = ROOT / "formats" / "manifest.json"
OUT = WEBUI_DIR / "page_index.json"

PAGE_RE = re.compile(r"(?:page|pg)[_-]?(\d+)", re.IGNORECASE)
CHAPTER_RE = re.compile(r"(\d+)")


def chapter_label(sheet):
    if not sheet:
        return None
    lower = sheet.lower()
    if "chapter" not in lower and "chptr" not in lower:
        return None
    number = CHAPTER_RE.search(sheet)
    return f"Chapter {int(number.group(1))}" if number else None


def page_number(source):
    if not source:
        return None
    match = PAGE_RE.search(Path(source).name)
    return int(match.group(1)) if match else None


def main():
    records = json.loads(MANIFEST.read_text(encoding="utf-8"))
    index = {}
    missing = 0
    for record in records:
        page = page_number(record.get("image_source"))
        if page is None:
            missing += 1
        index[record["id"]] = {
            "subject": record.get("subject"),
            "chapter": chapter_label(record.get("sheet")),
            "page": page,
            "source": Path(record.get("image_source") or "").name or None,
        }

    OUT.write_text(
        json.dumps(index, ensure_ascii=False, indent=0, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} ({len(index)} records, {missing} without a page, {OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
