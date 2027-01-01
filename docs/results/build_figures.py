# Build publication figures for the Results section from canonical values.
import json
import os
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

NAVY = "#1f3a5f"
STEEL = "#4a7ba7"
ORANGE = "#c26b3a"
GREY = "#8a9ba8"
LIGHT = "#e8edf2"
PALE_ORANGE = "#f3e4da"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 8,
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.6,
    "axes.titlesize": 8.6,
    "axes.labelsize": 7.8,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 7.0,
    "savefig.dpi": 300,
})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ results map
def fig_results_map():
    fig, ax = plt.subplots(figsize=(7.2, 3.55))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 78)
    ax.axis("off")

    cards = [
        (3, 42, 45, 30, ORANGE, "1", "OCR reference (F1)", "n = 136",
         ["Figure-only: DeepSeek 74.0, Qwen3-VL-8B 59.4",
          "Page: Gemini 93.1, dots.ocr 77.0",
          "Input matches the reference: crop or page.",
          "The reference text sets which systems lead."]),
        (52, 42, 45, 30, NAVY, "2", "Four formats", "n = 1,551",
         ["C split-MM 81.0    A text-only 79.9",
          "D integrated-MM 55.0    B text-in-image 50.4",
          "A − C: −1.1 points [−2.8, +0.5]",
          "B and D sit 26 to 31 points below C."]),
        (3, 6, 45, 30, STEEL, "3", "Confidence", "n = 200, format D",
         ["Stated confidence 88.6% vs accuracy 47.0%",
          "ECE 42.1 points [35.3, 48.9]",
          "AUC 0.644 [0.573, 0.715]",
          "90–100% bin: 159 items at 51.6% accuracy."]),
        (52, 6, 45, 30, GREY, "4", "Fine-tuned model", "n = 200",
         ["T-012 73.5% vs Qwen3.5-4B 75.5%",
          "Paired difference −2.0 [−10.0, +6.0]",
          "Biology +11.1; Chemistry −17.3",
          "Within the pre-registered 5-point bound."]),
    ]

    for x, y, w, h, colour, num, title, sub, lines in cards:
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.35,rounding_size=1.2",
                                    facecolor="#f7f9fb", edgecolor="#c9d2da",
                                    linewidth=0.6, zorder=1))
        ax.add_patch(Rectangle((x, y + h - 0.8), w, 0.9, facecolor=colour,
                               edgecolor="none", zorder=3))
        ax.text(x + 2.0, y + h - 4.2, num, ha="left", va="center",
                fontsize=10.5, fontweight="bold", color=colour, zorder=4)
        ax.text(x + 5.0, y + h - 4.2, title, ha="left", va="center",
                fontsize=9.0, fontweight="bold", color=NAVY, zorder=4)
        ax.text(x + w - 2.0, y + h - 4.2, sub, ha="right", va="center",
                fontsize=6.8, color="#555555", zorder=4)
        yy = y + h - 9.0
        for line in lines:
            ax.text(x + 2.0, yy, line, ha="left", va="top", fontsize=7.0,
                    color="#222222", zorder=4)
            yy -= 4.4

    ax.text(50, 1.6,
            "All contrasts are paired on identical items; intervals are 95% bootstrap.",
            ha="center", va="bottom", fontsize=6.8, color="#555555")
    save(fig, "fig1_results_map.png")


# ------------------------------------------------------------------ formats T-001
def line(ax, x, y, w, h=1.1, colour="#c9d2da"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=colour, edgecolor="none"))


def fig_formats_t001():
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 3.6))
    titles = ["(A) Text-only", "(B) Text-in-image (no figure)",
              "(C) Split-MM", "(D) Integrated-MM"]
    for ax, title in zip(axes.ravel(), titles):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title, fontsize=8.2, color=NAVY, pad=4)
        for spine in ax.spines.values():
            spine.set_color("#999999")
            spine.set_linewidth(0.7)

    def rows(ax, ys, widths, x=5):
        for y, w in zip(ys, widths):
            line(ax, x, y, w)

    def figbox(ax, x, y, w, h, label="figure"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#f3f0e8",
                               edgecolor=GREY, linewidth=0.7, hatch="///", zorder=3))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
                fontsize=6.2, color="#555555", zorder=4)

    ax = axes[0][0]
    rows(ax, [86, 79, 72], [92, 78, 88])
    rows(ax, [58, 51, 44, 37], [46, 42, 49, 40])
    ax.text(50, 14, "plain text, no image", ha="center", fontsize=6.7, color=ORANGE)

    ax = axes[0][1]
    rows(ax, [82, 74, 66], [90, 76, 84])
    rows(ax, [54, 46, 38, 30], [44, 40, 47, 38])
    ax.text(50, 14, "pixels only, no figure", ha="center", fontsize=6.7, color=ORANGE)

    ax = axes[1][0]
    rows(ax, [88, 81, 74], [92, 78, 88])
    rows(ax, [66, 59, 52, 45], [44, 40, 47, 38])
    figbox(ax, 56, 8, 38, 46, "figure\n(separate file)")
    ax.text(29, 14, "text + figure", ha="center", fontsize=6.7, color=ORANGE)

    ax = axes[1][1]
    figbox(ax, 56, 52, 38, 42, "figure\n(native width)")
    rows(ax, [88, 81, 74], [46, 47, 44])
    rows(ax, [44, 37, 30], [90, 84, 88])
    rows(ax, [22, 15, 8], [42, 39, 45], x=6)
    ax.text(50, 3.2, "text wraps around figure", ha="center", fontsize=6.7, color=ORANGE)

    fig.tight_layout(w_pad=1.2, h_pad=1.5)
    save(fig, "fig3_formats_t001.png")


# ------------------------------------------------------------------ OCR rank flip
def fig_ocr_ranking():
    figure_only = [
        ("DeepSeek V4.1 Flash", 74.0, "crop"),
        ("Qwen3-VL-8B", 59.4, "crop"),
        ("Qwen3.5-4B", 55.3, "crop"),
        ("Gemma-4-E4B", 51.2, "crop"),
        ("Gemini 3.1 Flash Lite", 43.6, "page"),
        ("Nanonets-OCR2-3B", 40.9, "crop"),
        ("Tesseract (figure)", 32.5, "crop"),
        ("RapidOCR", 27.9, "crop"),
        ("LFM3-VL-2B", 26.3, "crop"),
        ("dots.ocr", 17.6, "page"),
        ("Tesseract (page)", 16.4, "page"),
        ("OvisOCR2", 14.9, "crop"),
    ]
    page = [
        ("Gemini 3.1 Flash Lite", 93.1, "page", True),
        ("dots.ocr", 77.0, "page", True),
        ("Tesseract (page)", 64.4, "page", True),
        ("Qwen3-VL-8B", 29.8, "crop", False),
        ("Qwen3.5-4B", 29.0, "crop", False),
        ("Gemma-4-E4B", 26.2, "crop", False),
        ("Nanonets-OCR2-3B", 22.8, "crop", False),
        ("Tesseract (figure)", 19.4, "crop", False),
        ("RapidOCR", 14.1, "crop", False),
        ("OvisOCR2", 7.4, "crop", False),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(7.5, 4.35),
                             gridspec_kw={"width_ratios": [1.0, 1.0]})
    handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=ORANGE,
                      markersize=6, label="page input"),
               Line2D([0], [0], marker="s", color="none", markerfacecolor=NAVY,
                      markersize=6, label="figure crop")]

    for ax, rows, title in [
        (axes[0], [(n, v, inp, False) for n, v, inp in figure_only],
         "(a) Figure-only reference"),
        (axes[1], page, "(b) Full-page reference"),
    ]:
        names = [r[0] + (" †" if r[3] else "") for r in rows]
        vals = [r[1] for r in rows]
        cols = [ORANGE if r[2] == "page" else NAVY for r in rows]
        y = np.arange(len(rows))[::-1]
        ax.barh(y, vals, height=0.64, color=cols, edgecolor="none")
        for yi, v in zip(y, vals):
            ax.text(v + 1.2, yi, f"{v:.1f}", va="center", ha="left",
                    fontsize=6.8, color="#222222")
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=6.9)
        ax.set_ylim(-0.7, len(rows) - 0.3)
        ax.set_xlim(0, 108)
        ax.set_xlabel("F1")
        ax.set_title(title)
        ax.grid(axis="x", alpha=0.22)
        ax.set_axisbelow(True)
        ax.axvline(0, color="#444444", linewidth=0.5)
        ax.legend(handles=handles, loc="lower right", frameon=True,
                  framealpha=0.9, fontsize=6.4)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig4_ocr_ranking.png")


# ------------------------------------------------------------------ format contrasts
def fig_format_contrasts():
    rows = [
        ("Pilot, n = 200", "A − C", 1.0, -4.5, 6.5),
        ("Pilot, n = 200", "B − C", -29.5, -38.0, -21.0),
        ("Pilot, n = 200", "D − C", -28.5, -37.5, -19.5),
        ("Full, n = 1,551", "A − C", -1.1, -2.8, 0.5),
        ("Full, n = 1,551", "B − C", -30.6, -33.4, -27.7),
        ("Full, n = 1,551", "D − C", -26.0, -28.9, -23.1),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.35))
    y = np.arange(len(rows))[::-1]
    for i, (sample, lab, d, lo, hi) in enumerate(rows):
        colour = ORANGE if sample.startswith("Pilot") else NAVY
        ax.errorbar(d, y[i], xerr=[[d - lo], [hi - d]], fmt="o",
                    color=colour, capsize=3.5, lw=1.5, ms=5.2)
        ax.text(8.0, y[i], f"{d:+.1f}  [{lo:+.1f}, {hi:+.1f}]",
                va="center", ha="left", fontsize=7.0, color="#222222")
    ax.axvline(0, color="#999999", ls="--", lw=0.9)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r[0]}   {r[1]}" for r in rows])
    ax.set_xlim(-42, 38)
    ax.set_xlabel("Paired accuracy difference (percentage points)")
    ax.set_title("Format contrasts against Split-MM (C), 95% CI")
    ax.grid(axis="x", alpha=0.22)
    ax.set_axisbelow(True)
    handles = [Line2D([0], [0], marker="o", color=ORANGE, lw=1.4, label="pilot"),
               Line2D([0], [0], marker="o", color=NAVY, lw=1.4, label="full set")]
    ax.legend(handles=handles, loc="upper left", frameon=True, framealpha=0.9)
    fig.tight_layout()
    save(fig, "fig5_format_contrasts.png")


# ------------------------------------------------------------------ position accuracy
def fig_position_accuracy():
    acc = {
        "A": {"A": 83.9, "B": 84.3, "C": 72.9, "D": 59.0},
        "B": {"A": 50.0, "B": 56.9, "C": 18.8, "D": 59.0},
        "C": {"A": 91.9, "B": 86.3, "C": 52.1, "D": 64.1},
        "D": {"A": 33.9, "B": 60.8, "C": 39.6, "D": 59.0},
    }
    ns = {"A": 62, "B": 51, "C": 48, "D": 39}
    colors = {"A": STEEL, "B": ORANGE, "C": NAVY, "D": GREY}
    names = {"A": "A text-only", "B": "B text-in-image",
             "C": "C split-MM", "D": "D integrated-MM"}
    x = np.arange(4)
    w = 0.2
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for i, f in enumerate("ABCD"):
        vals = [acc[f][g] for g in "ABCD"]
        ax.bar(x + (i - 1.5) * w, vals, w, label=names[f], color=colors[f])
    ax.set_xticks(x)
    ax.set_xticklabels([f"gt {g}\n(n={ns[g]})" for g in "ABCD"])
    ax.set_ylim(0, 100)
    ax.set_ylabel("Accuracy (%)")
    ax.set_xlabel("Ground-truth option letter (option position in the source)")
    ax.set_title("Accuracy by ground-truth letter, Qwen3.5-4B (n = 200)")
    ax.legend(loc="upper right", ncol=2, frameon=True, framealpha=0.9)
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig6_position_accuracy.png")


# ------------------------------------------------------------------ translation
def fig_translation():
    rows = [
        ("Split-MM: EN − BN", 12.0, 5.5, 18.5),
        ("Text-only: EN − BN", 6.5, 1.0, 12.0),
        ("EN: Split-MM − text-only", 4.5, -0.5, 9.5),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    y = np.arange(len(rows))[::-1]
    for i, (lab, d, lo, hi) in enumerate(rows):
        ax.errorbar(d, y[i], xerr=[[d - lo], [hi - d]], fmt="o",
                    color=NAVY, capsize=4, lw=1.6, ms=5.5)
        ax.text(hi + 0.4, y[i], f"{d:+.1f} [{lo:+.1f}, {hi:+.1f}]",
                va="center", fontsize=7.2, color="#222222")
    ax.axvline(0, color="#999999", ls="--", lw=0.9)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlim(-4, 25)
    ax.set_xlabel("Paired accuracy difference (percentage points)")
    ax.set_title("Paired translation contrasts, n=200 (95% CI)")
    ax.grid(axis="x", alpha=0.22)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig7_translation_contrasts.png")


# ------------------------------------------------------------------ EN split-MM
def fig_en_split():
    data = [
        ("Gemini 3.1 Flash Lite", 96.32, 89.71, -6.62),
        ("Qwen3-VL-8B", 83.82, 81.62, -2.21),
        ("Qwen3.5-4B", 62.50, 68.38, 5.88),
        ("Nanonets-OCR2-3B", 32.35, 76.47, 44.12),
        ("LFM3-VL-2B", 52.21, 74.26, 22.06),
        ("Gemma-4-E4B", 47.79, 34.56, -13.24),
        ("OvisOCR2", 2.94, 5.15, 2.21),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    y = np.arange(len(data))[::-1]
    for i, (name, bn, en, delta) in enumerate(data):
        ax.plot([bn, en], [y[i], y[i]], color="#b9c4cf", lw=1.4, zorder=1)
        ax.scatter([bn], [y[i]], color=NAVY, s=28, zorder=3)
        ax.scatter([en], [y[i]], color=ORANGE, s=28, zorder=3)
        ax.text(101.0, y[i], f"{delta:+.2f}", va="center", ha="left",
                fontsize=7.0, color=ORANGE if delta > 0 else NAVY)
    ax.axvline(39.0, color="#666666", ls="--", lw=0.9)
    ax.text(39.8, -0.42, "majority 39.0%", fontsize=6.4, color="#555555",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    ax.set_yticks(y)
    ax.set_yticklabels([d[0] for d in data])
    ax.set_ylim(-0.72, len(data) - 0.28)
    ax.set_xlim(0, 114)
    ax.set_xlabel("Split-MM accuracy (%)")
    ax.set_title("Split-MM accuracy by language (n = 136 per arm)")
    ax.grid(axis="x", alpha=0.22)
    ax.set_axisbelow(True)
    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=NAVY,
                      markersize=6, label="Bangla"),
               Line2D([0], [0], marker="o", color="none", markerfacecolor=ORANGE,
                      markersize=6, label="English (translated)")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2),
              ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig8_en_split.png")


# ------------------------------------------------------------------ reliability
def fig_reliability():
    # Canonical bins from eval/CONFIDENCE_D2.md (10-bin reliability table).
    bins = [
        ("0–10%", 4, 0.0, 0.0),
        ("50–60%", 1, 50.0, 0.0),
        ("70–80%", 2, 75.0, 100.0),
        ("80–90%", 34, 80.1, 29.4),
        ("90–100%", 159, 93.1, 51.6),
    ]
    fig, ax = plt.subplots(figsize=(5.8, 4.0))
    ax.plot([0, 100], [0, 100], ls="--", lw=1.0, color="#8a9ba8", zorder=1)
    conf = np.array([b[2] for b in bins])
    acc = np.array([b[3] for b in bins])
    ns = np.array([b[1] for b in bins])
    sizes = 15 + 1.1 * ns
    ax.scatter(conf, acc, s=sizes, color=NAVY, alpha=0.85, edgecolor="white",
               linewidth=0.8, zorder=3)
    ax.annotate("0–10%  n=4", (0, 0), textcoords="offset points",
                xytext=(8, 9), fontsize=6.4, color="#333333", ha="left")
    ax.annotate("50–60%  n=1", (50, 0), textcoords="offset points",
                xytext=(0, 9), fontsize=6.4, color="#333333", ha="center")
    ax.annotate("70–80%  n=2", (75, 100), textcoords="offset points",
                xytext=(-8, -4), fontsize=6.4, color="#333333", ha="right")
    ax.annotate("80–90%  n=34", (80.1, 29.4), textcoords="offset points",
                xytext=(-8, 9), fontsize=6.4, color="#333333", ha="right")
    ax.annotate("90–100%  n=159", (93.1, 51.6), textcoords="offset points",
                xytext=(-8, 11), fontsize=6.4, color="#333333", ha="right")
    ax.axhline(47.0, color=ORANGE, ls=":", lw=1.0)
    ax.axvline(88.6, color=ORANGE, ls=":", lw=1.0)
    ax.text(2, 49.5, "accuracy 47.0%", fontsize=6.4, color=ORANGE, va="bottom")
    ax.text(87.0, 6.0, "mean confidence 88.6%", fontsize=6.4, color=ORANGE,
            rotation=90, va="bottom", ha="right")
    ax.set_xlim(-4, 104)
    ax.set_ylim(-6, 108)
    ax.set_xlabel("Stated confidence (%)")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Verbalized confidence against accuracy, format D (n = 200)")
    ax.grid(alpha=0.18)
    ax.set_axisbelow(True)
    ax.text(0.03, 0.96,
            "Accuracy 47.0%, mean confidence 88.6%\n"
            "ECE 42.1 points [35.3, 48.9]\nBrier 0.4112",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.6,
            color="#222222",
            bbox=dict(facecolor="white", edgecolor="#d5dce3", linewidth=0.5, pad=3.0))
    fig.tight_layout()
    save(fig, "fig9_reliability.png")


# ------------------------------------------------------------------ ROC and convergence
def _roc(y, s):
    pts = {(0.0, 0.0), (1.0, 1.0)}
    for t in np.unique(s):
        pred = s >= t
        tp = np.sum(pred & (y == 1))
        fp = np.sum(pred & (y == 0))
        fn = np.sum((~pred) & (y == 1))
        tn = np.sum((~pred) & (y == 0))
        pts.add((fp / (fp + tn) if fp + tn else 0.0,
                 tp / (tp + fn) if tp + fn else 0.0))
    pts = sorted(pts)
    x = np.array([p[0] for p in pts])
    yy = np.array([p[1] for p in pts])
    return x, yy, float(np.trapz(yy, x))


def fig_roc_convergence():
    with open(os.path.join(ROOT, "eval", "qwen3.5-4b-hauhaucs_t001_confD2.json"),
              encoding="utf-8") as fh:
        items = list(json.load(fh).values())
    y = np.array([1 if it["pred"] == it["gt"] else 0 for it in items])
    s = np.array([it["conf"] / 100.0 for it in items])

    fpr, tpr, auc = _roc(y, s)
    ks = list(range(10, len(items) + 1, 10))
    auc_k, acc_k = [], []
    for k in ks:
        _, _, a = _roc(y[:k], s[:k])
        auc_k.append(a)
        acc_k.append(100.0 * y[:k].mean())

    fig, axes = plt.subplots(1, 3, figsize=(7.5, 2.55),
                             gridspec_kw={"width_ratios": [1.0, 1.0, 1.0]})
    ax = axes[0]
    ax.plot([0, 1], [0, 1], ls="--", lw=0.9, color=GREY)
    ax.plot(fpr, tpr, color=NAVY, lw=1.7)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("(a) ROC, AUC 0.6444")
    ax.text(0.04, 0.92, "AUC 0.6444\n95% CI 0.5732–0.7150",
            transform=ax.transAxes, fontsize=6.3, va="top",
            bbox=dict(facecolor="white", edgecolor="#d5dce3", lw=0.5, pad=2.5))
    ax.grid(alpha=0.18)

    ax = axes[1]
    ax.plot(ks, auc_k, color=NAVY, lw=1.5, marker="o", ms=2.6)
    ax.axvline(190, color=ORANGE, ls=":", lw=1.0)
    ax.text(186, 0.42, "k = 190", fontsize=6.3, color=ORANGE, ha="right")
    ax.set_xlim(0, 205); ax.set_ylim(0.35, 0.85)
    ax.set_xlabel("Items k (run order)")
    ax.set_ylabel("AUC over first k items")
    ax.set_title("(b) AUC convergence")
    ax.grid(alpha=0.18)

    ax = axes[2]
    ax.plot(ks, acc_k, color=ORANGE, lw=1.5, marker="s", ms=2.6)
    ax.axhline(47.0, color=GREY, ls="--", lw=0.9)
    ax.text(4, 22.0, "final 47.0%", fontsize=6.3, color="#555555")
    ax.set_xlim(0, 205); ax.set_ylim(20, 60)
    ax.set_xlabel("Items k (run order)")
    ax.set_ylabel("Running accuracy (%)")
    ax.set_title("(c) Running accuracy")
    ax.grid(alpha=0.18)

    fig.tight_layout(w_pad=0.9)
    save(fig, "fig10_roc_convergence.png")


# ------------------------------------------------------------------ copy/crop assets
def copy_assets():
    shutil.copyfile(os.path.join(ROOT, "docs", "methodology", "figures", "fig3_corpus.png"),
                    os.path.join(OUT, "fig2_corpus.png"))

    # T-012 architecture: crop the diagram panel out of the rendered visual check.
    src = Image.open(os.path.join(ROOT, "docs", "proposed-model",
                                  "t012_archify.visual-check.1440x900.light.png")).convert("RGB")
    # Central diagram plus legend; exclude top chrome and right-side zoom bar.
    crop = src.crop((232, 136, 1210, 630))
    crop.save(os.path.join(OUT, "fig11_t012_architecture.png"))


if __name__ == "__main__":
    fig_results_map()
    fig_formats_t001()
    fig_ocr_ranking()
    fig_format_contrasts()
    fig_position_accuracy()
    fig_translation()
    fig_en_split()
    fig_reliability()
    fig_roc_convergence()
    copy_assets()
    print("figures written to", OUT)
