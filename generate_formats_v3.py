import sys, io, os, json, warnings

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
warnings.filterwarnings("ignore")
from PIL import Image
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np

SRC_JSON = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\full_merged.json"
SRC_IMAGES = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\output\images"
)
OUT_DIR = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\formats_v3"
FONT_PATH = r"C:\Users\YourName\Documents\3rd_paper\fonts\NotoSans-Regular.ttf"
os.makedirs(OUT_DIR, exist_ok=True)

fm.fontManager.addfont(FONT_PATH)
plt.rcParams["font.family"] = "Noto Sans"
plt.rcParams["font.sans-serif"] = ["Noto Sans"]
plt.rcParams["axes.unicode_minus"] = False

DPI = 150


def make_integrated_mm(item):
    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path):
        return None
    original = Image.open(img_path).convert("RGB")

    q = item["question"]["bn"]
    opts = item["options"]
    gt = item["ground_truth"]

    ow, oh = original.size
    img_w_inches = ow / DPI
    img_h_inches = oh / DPI
    total_w = max(img_w_inches + 0.6, 6)
    total_h = 2.8 + img_h_inches + 0.3

    fig = plt.figure(figsize=(total_w, total_h), facecolor="white")
    fig.patch.set_facecolor("white")

    # Text region at top
    y_pos = 0.97
    fig.text(
        0.04,
        y_pos,
        "প্রশ্ন:",
        fontsize=15,
        fontweight="bold",
        color="#000080",
        fontfamily="Noto Sans",
        va="top",
        ha="left",
    )
    y_pos -= 0.055
    fig.text(
        0.04,
        y_pos,
        q,
        fontsize=11,
        color="black",
        fontfamily="Noto Sans",
        va="top",
        ha="left",
        wrap=True,
    )
    y_pos -= 0.01

    # Estimate question height
    q_lines = max(1, len(q) // 50 + 1)
    y_pos -= q_lines * 0.035

    for letter in ["A", "B", "C", "D"]:
        colors = {"A": "#CC2222", "B": "#227722", "C": "#2222BB", "D": "#994422"}
        fig.text(
            0.04,
            y_pos,
            letter + ".  " + opts[letter],
            fontsize=9,
            color=colors[letter],
            fontfamily="Noto Sans",
            va="top",
            ha="left",
            wrap=True,
        )
        y_pos -= 0.035

    # Image below
    img_area = y_pos - 0.05
    bottom_margin = 0.02
    usable_h = img_area - bottom_margin
    img_h_frac = min(img_h_inches / total_h, usable_h)
    img_frac = img_h_frac / total_h if total_h else 0.3
    ax = fig.add_axes([0.04, 0.02, 0.92, img_h_frac])
    ax.imshow(original)
    ax.axis("off")

    return fig


def make_text_in_image_mm(item):
    img_path = os.path.join(SRC_IMAGES, os.path.basename(item["image"]))
    if not os.path.exists(img_path):
        return None
    original = Image.open(img_path).convert("RGB")

    q = item["question"]["bn"]
    opts = item["options"]

    ow, oh = original.size
    total_w = 7.5
    img_h_inches = (oh / ow) * 5.5 if ow > 0 else 4
    img_h_inches = min(img_h_inches, 5)
    total_h = 3.0 + img_h_inches + 0.3

    fig = plt.figure(figsize=(total_w, total_h), facecolor="white")
    fig.patch.set_facecolor("white")

    y_pos = 0.97
    fig.text(
        0.04,
        y_pos,
        "প্রশ্ন:",
        fontsize=16,
        fontweight="bold",
        color="#000080",
        fontfamily="Noto Sans",
        va="top",
        ha="left",
    )
    y_pos -= 0.06
    fig.text(
        0.04,
        y_pos,
        q,
        fontsize=12,
        color="black",
        fontfamily="Noto Sans",
        va="top",
        ha="left",
        wrap=True,
    )
    y_pos -= 0.01

    q_lines = max(1, len(q) // 55 + 1)
    y_pos -= q_lines * 0.04

    for letter in ["A", "B", "C", "D"]:
        colors = {"A": "#CC2222", "B": "#227722", "C": "#2222BB", "D": "#994422"}
        fig.text(
            0.04,
            y_pos,
            letter + ".  " + opts[letter],
            fontsize=10,
            color=colors[letter],
            fontfamily="Noto Sans",
            va="top",
            ha="left",
            wrap=True,
        )
        y_pos -= 0.038

    img_area = y_pos - 0.05
    img_h_frac = min(img_h_inches / total_h, img_area - 0.02)
    ax = fig.add_axes([0.04, 0.02, 0.92, img_h_frac])
    ax.imshow(original)
    ax.axis("off")

    return fig


data = json.load(open(SRC_JSON, encoding="utf-8"))
print("Loaded " + str(len(data)) + " questions")

for item in data:
    qid = item["id"]

    fig = make_integrated_mm(item)
    if fig:
        fig.savefig(
            os.path.join(OUT_DIR, qid + "_integrated.png"),
            dpi=DPI,
            bbox_inches="tight",
            pad_inches=0.1,
            facecolor="white",
            edgecolor="none",
        )
        plt.close(fig)

    fig2 = make_text_in_image_mm(item)
    if fig2:
        fig2.savefig(
            os.path.join(OUT_DIR, qid + "_textinimage.png"),
            dpi=DPI,
            bbox_inches="tight",
            pad_inches=0.1,
            facecolor="white",
            edgecolor="none",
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
