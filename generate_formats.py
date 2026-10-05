import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
import textwrap

# === CONFIG ===
SRC_JSON = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json"
SRC_IMAGES = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\images"
)
OUT_DIR = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\formats"
FONT_PATH = r"C:\Users\YourName\Documents\3rd_paper\fonts\NotoSansBengali-Regular.ttf"
os.makedirs(OUT_DIR, exist_ok=True)

# Load data
with open(SRC_JSON, encoding="utf-8") as f:
    data = json.load(f)

print("Loaded " + str(len(data)) + " questions")

font_small = ImageFont.truetype(FONT_PATH, 20)
font_med = ImageFont.truetype(FONT_PATH, 26)
font_large = ImageFont.truetype(FONT_PATH, 32)
bg_color = (255, 255, 255)
text_color = (0, 0, 0)
option_colors = {
    "A": (200, 50, 50),
    "B": (50, 120, 50),
    "C": (50, 50, 180),
    "D": (150, 80, 50),
}


def wrap_text(text, font, max_width, draw):
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        test = cur + " " + w if cur else w
        if draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make_integrated_mm(item):
    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path):
        return None

    original = Image.open(img_path).convert("RGB")
    ow, oh = original.size

    # Build text overlay
    q = item["question"]["bn"]
    opts = item["options"]

    # Create text canvas
    margin = 20
    canvas_w = ow + 2 * margin
    text_h = 250
    canvas_h = oh + text_h + 3 * margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), bg_color)
    canvas.paste(original, (margin, text_h + margin))

    draw = ImageDraw.Draw(canvas)
    max_text_w = canvas_w - 2 * margin

    # Draw question
    draw.text((margin, 10), "প্রশ্ন:", fill=(0, 0, 150), font=font_large)
    y = 50
    q_lines = wrap_text(q, font_med, max_text_w, draw)
    for line in q_lines:
        draw.text((margin, y), line, fill=text_color, font=font_med)
        y += 32

    y += 10
    for letter in ["A", "B", "C", "D"]:
        opt_text = letter + ". " + opts[letter]
        opt_lines = wrap_text(opt_text, font_small, max_text_w, draw)
        for line in opt_lines:
            draw.text((margin, y), line, fill=option_colors[letter], font=font_small)
            y += 24
        y += 4

    return canvas


def make_text_in_image_mm(item):
    q = item["question"]["bn"]
    opts = item["options"]

    margin = 20
    max_w = 800
    draw_test = ImageDraw.Draw(Image.new("RGB", (1, 1)))

    # Estimate height
    h = margin
    lines = []
    h += 40  # "প্রশ্ন:" title
    q_lines2 = wrap_text(q, font_med, max_w - 2 * margin, draw_test)
    for l in q_lines2:
        lines.append(("text", l, font_med, text_color))
        h += 32
    h += 14
    for letter in ["A", "B", "C", "D"]:
        opt_text2 = letter + ". " + opts[letter]
        ol = wrap_text(opt_text2, font_small, max_w - 2 * margin, draw_test)
        for l in ol:
            lines.append(("text", l, font_small, option_colors[letter]))
            h += 24
        h += 4

    # Now place image below text
    img_path2 = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path2):
        return None
    orig = Image.open(img_path2).convert("RGB")
    scale = min((max_w - 2 * margin) / orig.width, 0.85)
    new_w = int(orig.width * scale)
    new_h2 = int(orig.height * scale)
    orig_resized = orig.resize((new_w, new_h2))

    total_h = h + margin + new_h2 + margin
    canvas2 = Image.new("RGB", (max_w, int(total_h)), bg_color)
    draw2 = ImageDraw.Draw(canvas2)

    # Draw text on canvas
    y2 = margin
    draw2.text((margin, y2), "প্রশ্ন:", fill=(0, 0, 150), font=font_large)
    y2 += 40
    for typ, txt, fnt, clr in lines:
        draw2.text((margin, y2), txt, fill=clr, font=fnt)
        y2 += 24 if typ == "text" else 32

    y2 += 10
    canvas2.paste(orig_resized, (int((max_w - new_w) / 2), y2))

    return canvas2


def make_text_only(item):
    q = item["question"]["bn"]
    opts = item["options"]
    lines = ["প্রশ্ন: " + q, ""]
    for letter in ["A", "B", "C", "D"]:
        lines.append(letter + ". " + opts[letter])
    lines.append("")
    lines.append("সঠিক উত্তর: " + item["ground_truth"])
    return "\n".join(lines)


# Process all questions
for item in data:
    qid = item["id"]

    # Integrated-MM
    integrated = make_integrated_mm(item)
    if integrated:
        integrated.save(os.path.join(OUT_DIR, qid + "_integrated.png"))

    # Text-in-image-MM
    timg = make_text_in_image_mm(item)
    if timg:
        timg.save(os.path.join(OUT_DIR, qid + "_textinimage.png"))

    # Text-only (write as txt)
    text_only = make_text_only(item)
    with open(os.path.join(OUT_DIR, qid + "_textonly.txt"), "w", encoding="utf-8") as f:
        f.write(text_only)

    print("Done: " + qid)

print("\n=== COMPLETE ===")
print("Output: " + OUT_DIR)
files = os.listdir(OUT_DIR)
print("Files created: " + str(len(files)))
for f in sorted(files):
    sz = os.path.getsize(os.path.join(OUT_DIR, f))
    print("  " + f + " (" + str(sz) + " bytes)")
