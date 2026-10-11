"""merge_verdicts.py - add human verdicts without rewriting the whole state file"""
import json, io, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
STATE = r'C:\Users\YourName\Documents\3rd_paper\ocr\reference_check_state.json'

# verdict, visual_type, note, corrected_reference (None means keep the original)
ADD = {
    "CHEM_7f46d08f": None, "PHYS_0f23091b": None, "CHEM_94332ba2": None,
    "BIO_3dbaf513": None, "PHYS_36bd03d5": None, "PHYS_713969ca": None,
    "PHYS_19fa8e02": None, "BIO_69fe7738": None, "BIO_0ed3fe13": None,
    "CHEM_bfec3331": None, "PHYS_578e2467": None, "BIO_b1df99ec": None,

    "BIO_09eaa46d": ("partial", "table",
        "76-word food-energy table, both panels. 75 of 76 correct. One wrong "
        "word: reference reads 'পালংশাক' where the figure prints 'কলমিশাক' "
        "(water spinach). Same numerical row value of 28, so only the food name "
        "is wrong. This is the same class of error a classical OCR engine makes "
        "- two visually similar Bangla words - and it is the first real "
        "reference error found in 22 figures.",
        "x"),

    "PHYS_0053e4ac": ("ok", "circuit",
        "Four battery groups labelled 1.5 V, 3 V, +1.5 V, -1.5 V and -3 V; the "
        "third group carries both a +1.5 V and a -1.5 V label. All five "
        "transcribed.", None),

    "PHYS_3fb79454": ("ok", "graph",
        "Y ticks 100/80/60/40/20/0, rotated Y label তাপমাত্রা (°C), X label সময় "
        "(s). The X axis has no printed tick numbers and the reference correctly "
        "invents none.", None),

    "PHYS_04eb32aa": ("ok", "formula",
        "P = W/t with W over t as a stacked fraction, transcribed as linear text "
        "with the symbols correct.", None),
    "BIO_55d67a7e": ("partial", "diagram",
        "Embryo sac: the reference misses 6 of 24 printed labels on the stamen "
        "side - পরাগকোষ, বিকাশী পরাগধরণী, দাঁতপূর্ণি, পুষ্পলজ্জা - and on the "
        "ovule side মাইক্রোপাইল and ফুনিপলি (ধর্মপত্রিকা). It also transcribes "
        "the antipodal-cell label as 'প্রতিপাদ কোষ' where the figure prints "
        "'অ্যান্টিপোডাল কোষ'. Incompleteness of this size understates any "
        "contender's recall, because labels that exist in the figure are absent "
        "from the reference and cannot be scored as recovered.", None),

    "PHYS_64eb1d83": ("ok", "circuit",
        "Two battery groups, (a) +1.5 V and (b) -1.5 V, each earthed. All four "
        "labels present.", None),

    "BIO_dd07dbc2": ("partial", "diagram",
        "BMI chart: heading, পুরুষ, নারী, four weight categories and four numeric "
        "ranges all correct and correctly duplicated across both panels. The one "
        "label the reference misses is the 'শ্রেণি' tab at the top of each panel. "
        "24 of 25 labels recovered.", None),

    "BIO_0dc9ed0b": ("ok", "photo",
        "Microscope, figure rotated in place. All eight part labels present and "
        "correctly transcribed: লেন্স, নল, ক্লিপ, মঞ্চ, স্থিরক, দণ্ড, দর্পণ, "
        "ভিত্তি. Rotation did not corrupt the transcription.", None),

    "CHEM_fc711770": ("partial", "table",
        "Group 17 halogens, all six elements with number/mass/symbol/English/"
        "Bangla. The English names are transcribed exactly as printed, including "
        "the textbook's own misspelling 'Cholorine', which is correct behaviour. "
        "One error: the reference writes 'Tenessine' where the figure prints "
        "'Tennessine' with a doubled n.", None),

    "CHEM_5809d80d": ("ok", "formula",
        "n = V / 22.4 with 22.4 as the denominator. Transcribed correctly.", None),

    "PHYS_22b920d8": ("ok", "graph",
        "Velocity-time graph: rotated Y label বেগ, X label সময়, and the four "
        "curve markers A B C D. All six present.", None),

    "BIO_063c0779": ("ok", "formula",
        "Fermentation equation complete: C6H12O6 গ্লুকোজ, এনজাইম over the arrow, "
        "2C2H5OH ইথাইল অ্যালকোহল, 2CO2, and শক্তি (56 k Cal / Mole). Subscripts "
        "normalised to plain digits as elsewhere.", None),

    "BGS_da052511": ("unreadable", "diagram",
        "This is the figure I earlier ruled illegible, and the earlier claim was "
        "wrong in its specifics but right in substance. I can now read box two as "
        "বিমান চলাচলের উপযোগী, which the reference has correctly. But box one and "
        "box three do not resolve: the reference reads বায়ু স্থির and ঝড়বৃষ্টির "
        "প্রাদুর্ভাব নেই, while at this resolution I read them differently. The "
        "file is a small blurred jpg. No confident transcription exists for this "
        "figure from either source, so it must be excluded from OCR scoring "
        "rather than scored against a reference nobody can verify.", None),
}

state = json.load(open(STATE, encoding='utf-8'))
added = 0
for k, v in ADD.items():
    if v is None:
        continue
    if k in state:
        continue
    verdict, vt, note, corr = v
    state[k] = {'visual_type': vt, 'verdict': verdict, 'note': note,
                'corrected_reference': corr}
    added += 1
json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

from collections import Counter
c = Counter(v['verdict'] for v in state.values())
print(f'{len(state)} verified   ' + '   '.join(f'{k} {n}' for k, n in c.most_common()))
print(f'this run added {added}')
bad = (c['wrong'] + 0.5 * c.get('partial', 0)) / len(state) * 100
print(f'reference error rate so far {bad:.1f}%  (partial scored 0.5)')
