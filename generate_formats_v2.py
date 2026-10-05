import sys, io, os, json, textwrap

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from PIL import Image
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

SRC_JSON = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json"
SRC_IMAGES = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\images"
)
OUT_DIR = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\formats_v2"
FONT_PATH = r"C:\Users\YourName\Documents\3rd_paper\fonts\NotoSansBengali-Regular.ttf"
os.makedirs(OUT_DIR, exist_ok=True)

font_prop = fm.FontProperties(fname=FONT_PATH)
font_prop_big = fm.FontProperties(fname=FONT_PATH, size=16)
font_prop_small = fm.FontProperties(fname=FONT_PATH, size=11)
font_prop_title = fm.FontProperties(fname=FONT_PATH, size=18)

DPI = 150


def draw_bangla_text(
    fig, x, y, text, font_prop=font_prop_small, color="black", va="top"
):
    fig.text(
        x, y, text, fontproperties=font_prop, color=color, va=va, ha="left", wrap=True
    )


def make_integrated_mm(item):
    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path):
        return None
    original = Image.open(img_path).convert("RGB")
    ow, oh = original.size

    q = item["question"]["bn"]
    opts = item["options"]

    margin = 0.03
    text_h_inches = 2.0
    img_w_inches = ow / DPI
    img_h_inches = oh / DPI
    total_w = max(img_w_inches, 6)
    total_h = text_h_inches + img_h_inches + 0.5

    fig = plt.figure(figsize=(total_w, total_h), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")

    # Draw text region
    y_pos = 1 - margin
    draw_bangla_text(fig, margin, y_pos, "প্রশ্ন:", font_prop_title, "#000080")
    y_pos -= 0.12
    draw_bangla_text(fig, margin, y_pos, q, font_prop_big, "black")

    opt_text = ""
    for letter in ["A", "B", "C", "D"]:
        color_map = {"A": "#CC3333", "B": "#338833", "C": "#3333BB", "D": "#995533"}
        opt_text += (
            letter + ". " + opts[letter] + "\n\n"
            if letter != "D"
            else letter + ". " + opts[letter]
        )

    y_pos -= 0.06

    # Draw each option
    for letter in ["A", "B", "C", "D"]:
        color_map = {"A": "#CC3333", "B": "#338833", "C": "#3333BB", "D": "#995533"}
        draw_bangla_text(
            fig,
            margin,
            y_pos,
            letter + ". " + opts[letter],
            font_prop_small,
            color_map[letter],
        )
        y_pos -= 0.055

    # Place image below text
    img_y = y_pos - 0.15
    img_ax = fig.add_axes(
        [margin, 0.02, min(img_w_inches / total_w, 0.94), img_h_inches / total_h]
    )
    img_ax.imshow(original)
    img_ax.axis("off")

    return fig


def make_text_in_image_mm(item):
    q = item["question"]["bn"]
    opts = item["options"]

    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path):
        return None
    original = Image.open(img_path).convert("RGB")
    ow, oh = original.size

    total_w = 7
    img_h_inches = (oh / ow) * 5 if ow > 0 else 4
    img_h_inches = min(img_h_inches, 5)
    text_h = 2.5
    total_h = text_h + img_h_inches + 0.5

    fig = plt.figure(figsize=(total_w, total_h), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")

    margin = 0.03
    y_pos = 1 - margin
    draw_bangla_text(fig, margin, y_pos, "প্রশ্ন:", font_prop_title, "#000080")
    y_pos -= 0.12
    draw_bangla_text(fig, margin, y_pos, q, font_prop_big, "black")
    y_pos -= 0.06

    for letter in ["A", "B", "C", "D"]:
        color_map = {"A": "#CC3333", "B": "#338833", "C": "#3333BB", "D": "#995533"}
        opt_text = letter + ". " + opts[letter]
        draw_bangla_text(
            fig, margin, y_pos, opt_text, font_prop_small, color_map[letter]
        )
        y_pos -= 0.055

    img_y = y_pos - 0.15
    img_h_frac = img_h_inches / total_h
    img_ax = fig.add_axes([margin, 0.02, 0.94, img_h_frac])
    img_ax.imshow(original)
    img_ax.axis("off")

    return fig


for item in json.load(open(SRC_JSON, encoding="utf-8")):
    qid = item["id"]

    fig = make_integrated_mm(item)
    if fig:
        fig.savefig(
            os.path.join(OUT_DIR, qid + "_integrated.png"),
            dpi=DPI,
            bbox_inches="tight",
            pad_inches=0.1,
        )
        plt.close(fig)

    fig2 = make_text_in_image_mm(item)
    if fig2:
        fig2.savefig(
            os.path.join(OUT_DIR, qid + "_textinimage.png"),
            dpi=DPI,
            bbox_inches="tight",
            pad_inches=0.1,
        )
        plt.close(fig2)

    q = item["question"]["bn"]
    opts = item["options"]
    lines = ["প্রশ্ন: " + q, ""]
    for letter in ["A", "B", "C", "D"]:
        lines.append(letter + ". " + opts[letter])
    lines.append("")
    lines.append("সঠিক উত্তর: " + item["ground_truth"])
    with open(os.path.join(OUT_DIR, qid + "_textonly.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("Done: " + qid)

print("\nOUTPUT: " + OUT_DIR)
for f in sorted(os.listdir(OUT_DIR)):
    sz = os.path.getsize(os.path.join(OUT_DIR, f))
    print("  " + f + " (" + str(sz) + " bytes)")
