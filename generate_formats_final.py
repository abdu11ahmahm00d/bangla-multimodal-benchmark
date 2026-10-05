import sys, io, os, json, base64

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from playwright.sync_api import sync_playwright

SRC_JSON = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json"
SRC_IMAGES = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\images"
)
OUT_DIR = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\formats_final"
FONT_PATH = r"C:\Users\YourName\Documents\3rd_paper\fonts\NotoSans-Regular.ttf"
os.makedirs(OUT_DIR, exist_ok=True)

with open(SRC_JSON, encoding="utf-8") as f:
    data = json.load(f)

print("Loaded " + str(len(data)) + " questions")


def read_image_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def question_html(item):
    q = item["question"]["bn"]
    opts = item["options"]
    gt = {"A": "#CC3333", "B": "#338833", "C": "#3333BB", "D": "#995533"}

    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    img_b64 = read_image_b64(img_path) if os.path.exists(img_path) else ""

    opts_html = ""
    for letter in ["A", "B", "C", "D"]:
        opts_html += f'<div class="option" style="color:{gt[letter]}"><span class="opt-label">{letter}.</span> {opts[letter]}</div>\n'

    gt_letter = item["ground_truth"]
    gt_text = opts[gt_letter]

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
    @font-face {{
        font-family: 'Noto';
        src: url('file:///{FONT_PATH.replace(chr(92), "/")}') format('truetype');
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: 'Noto', sans-serif;
        background: white;
        padding: 20px;
        max-width: 1000px;
    }}
    .question-label {{
        color: #000080;
        font-size: 20px;
        font-weight: bold;
        margin-bottom: 6px;
    }}
    .question-text {{
        font-size: 16px;
        color: black;
        margin-bottom: 8px;
        line-height: 1.5;
    }}
    .option {{
        font-size: 13px;
        margin: 3px 0;
        padding: 2px 0;
        line-height: 1.4;
    }}
    .opt-label {{
        font-weight: bold;
    }}
    .answer {{
        font-size: 14px;
        color: #006600;
        margin-top: 10px;
        font-weight: bold;
    }}
    .image-container {{
        text-align: center;
        margin-top: 12px;
    }}
    .image-container img {{
        max-width: 100%;
        height: auto;
    }}
    </style>
    </head>
    <body>
        <div class="question-label">প্রশ্ন:</div>
        <div class="question-text">{q}</div>
        {opts_html}
        <div class="image-container">
            <img src="data:image/png;base64,{img_b64}">
        </div>
    </body>
    </html>
    """


def textinimage_html(item):
    q = item["question"]["bn"]
    opts = item["options"]
    gt = {"A": "#CC3333", "B": "#338833", "C": "#3333BB", "D": "#995533"}

    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    img_b64 = read_image_b64(img_path) if os.path.exists(img_path) else ""

    opts_html = ""
    for letter in ["A", "B", "C", "D"]:
        opts_html += f'<div class="option" style="color:{gt[letter]}"><span class="opt-label">{letter}.</span> {opts[letter]}</div>\n'

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
    @font-face {{
        font-family: 'Noto';
        src: url('file:///{FONT_PATH.replace(chr(92), "/")}') format('truetype');
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: 'Noto', sans-serif;
        background: white;
        padding: 20px;
        max-width: 800px;
    }}
    .question-label {{
        color: #000080;
        font-size: 22px;
        font-weight: bold;
        margin-bottom: 6px;
    }}
    .question-text {{
        font-size: 18px;
        color: black;
        margin-bottom: 8px;
        line-height: 1.5;
    }}
    .option {{
        font-size: 15px;
        margin: 4px 0;
        padding: 2px 0;
        line-height: 1.4;
    }}
    .opt-label {{
        font-weight: bold;
    }}
    .image-container {{
        text-align: center;
        margin-top: 15px;
    }}
    .image-container img {{
        max-width: 100%;
        height: auto;
    }}
    </style>
    </head>
    <body>
        <div class="question-label">প্রশ্ন:</div>
        <div class="question-text">{q}</div>
        {opts_html}
        <div class="image-container">
            <img src="data:image/png;base64,{img_b64}">
        </div>
    </body>
    </html>
    """


with sync_playwright() as p:
    browser = p.chromium.launch()

    for item in data:
        qid = item["id"]

        # Integrated-MM
        html = question_html(item)
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        page.wait_for_timeout(500)
        page.screenshot(
            path=os.path.join(OUT_DIR, qid + "_integrated.png"), full_page=True
        )
        page.close()

        # Text-in-image-MM
        html2 = textinimage_html(item)
        page2 = browser.new_page()
        page2.set_content(html2, wait_until="networkidle")
        page2.wait_for_timeout(500)
        page2.screenshot(
            path=os.path.join(OUT_DIR, qid + "_textinimage.png"), full_page=True
        )
        page2.close()

        # Text-only
        q = item["question"]["bn"]
        opts = item["options"]
        lines = ["প্রশ্ন: " + q, ""]
        for letter in ["A", "B", "C", "D"]:
            lines.append(letter + ". " + opts[letter])
        lines.append("")
        lines.append("সঠিক উত্তর: " + item["ground_truth"])
        with open(
            os.path.join(OUT_DIR, qid + "_textonly.txt"), "w", encoding="utf-8"
        ) as f:
            f.write("\n".join(lines))

        print("Done: " + qid)

    browser.close()

print("\nOUTPUT: " + OUT_DIR)
for f in sorted(os.listdir(OUT_DIR)):
    sz = os.path.getsize(os.path.join(OUT_DIR, f))
    print("  " + f + " (" + str(sz) + " bytes)")
