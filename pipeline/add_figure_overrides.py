import json

P = r'C:\Users\YourName\Documents\3rd_paper\pipeline\overrides.json'
d = json.load(open(P, encoding='utf-8-sig'))

d['visual_type_note'] = (
    "Keyed by the image file's own name, because visual_type is a property of "
    "the figure, not of any one row. Contributors frequently wrote the "
    "visual_type column to agree with the filename they typed rather than with "
    "the figure itself, so once the descriptor tier matched the sheet to the "
    "real file these became checkable. Each entry was confirmed by looking at "
    "the image."
)

d['visual_type_by_image'] = {
    "Bio_Page_53_3.03 (01).png": {
        "visual_type": "diagram",
        "reason": "Labelled plant cell in metaphase: spindle fibres, "
                  "chromosomes and leader lines. The sheet called it 'photo' "
                  "because the filename it referenced carried the word photo.",
        "confidence": "certain",
    },
    "Bio_Page_54_3.04.png": {
        "visual_type": "diagram",
        "reason": "Two labelled cell-division diagrams, plant and animal, with "
                  "spindle, chromosome, equatorial plate and cell plate named. "
                  "Sheet said 'photo'.",
        "confidence": "certain",
    },
    "Bio_Page_55_3.05.png": {
        "visual_type": "diagram",
        "reason": "Anaphase in plant and animal cell with a chromosome-count "
                  "legend. Sheet said 'photo'.",
        "confidence": "certain",
    },
    "Bio_Page_55_3.06.png": {
        "visual_type": "diagram",
        "reason": "Telophase and cytokinesis with nuclear membrane, "
                  "chromosome, cell plate and new wall labelled. Sheet said "
                  "'photo'.",
        "confidence": "certain",
    },
    "Bio_Page_142_table.png": {
        "visual_type": "table",
        "reason": "A green-bordered grid of karyotypes, one per blood group. "
                  "The sheet named the file 'Bio_Page_142_flowchart.png' and "
                  "set visual_type to flowchart, but the questions themselves "
                  "read 'prodyita sarani anusar' - according to the given table.",
        "confidence": "certain",
    },
}

json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('figure-level visual_type corrections:', len(d['visual_type_by_image']))
print('row-level overrides still:', len(d['overrides']))