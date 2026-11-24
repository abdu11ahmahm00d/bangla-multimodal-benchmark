import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

NAVY = "#1f3a5f"
STEEL = "#4a7ba7"
ORANGE = "#c26b3a"
GREY = "#8a9ba8"
LIGHT = "#e8edf2"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 8,
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.6,
    "savefig.dpi": 300,
})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(7.2, 2.55))
    ax.set_xlim(0, 101)
    ax.set_ylim(0, 34)
    ax.axis("off")

    stages = [
        ("Corpus", "1,551 items\n4 subjects\n436 images", "NCTB Class 9-10\nfour student annotators"),
        ("OCR reference", "136 figures\n126 scoreable", "image-only transcription\nverified entry by entry"),
        ("Formats", "A / B / C / D\n1,551 each", "1,000 px canvas\nshaped Bangla type"),
        ("Inference", "9 OCR systems\n1 MCQ baseline", "local GPU\none prompt per image"),
        ("Scoring", "8 metrics\n2 references", "grapheme level\npaired bootstrap"),
    ]

    w, h, gap = 17.0, 11.0, 3.4
    x = 1.0
    centres = []
    for i, (title, body, note) in enumerate(stages):
        box = FancyBboxPatch((x, 17), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
                             linewidth=0.8, edgecolor=NAVY, clip_on=False,
                             facecolor=LIGHT if i % 2 == 0 else "white")
        ax.add_patch(box)
        ax.text(x + w / 2, 26.0, title, ha="center", va="center",
                fontsize=7.9, fontweight="bold", color=NAVY)
        ax.text(x + w / 2, 21.9, body, ha="center", va="center",
                fontsize=7.2, color="#222222", linespacing=1.35)
        ax.text(x + w / 2, 11.2, note, ha="center", va="center",
                fontsize=6.4, color="#555555", linespacing=1.35)
        centres.append(x + w / 2)
        if i < len(stages) - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.3, 22.5), (x + w + gap - 0.3, 22.5),
                                         arrowstyle="-|>", mutation_scale=9,
                                         linewidth=0.9, color=NAVY))
        x += w + gap

    ax.plot([1.0, 98.0], [14.4, 14.4], color="#cccccc", linewidth=0.6)
    ax.text(50, 2.2,
            "Paired analysis on identical items   ·   seven admission gates before any number is quoted",
            ha="center", va="center", fontsize=7.0, color=NAVY)
    save(fig, "fig1_pipeline.png")


def line(x, y, w, h=1.0, colour="#c9d2da"):
    return Rectangle((x, y), w, h, facecolor=colour, edgecolor="none")


def fig_formats():
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 3.6))
    titles = ["(A) Text-only", "(B) Text-in-image-MM",
              "(C) Split-MM", "(D) Integrated-MM"]
    for ax, title in zip(axes.ravel(), titles):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title, fontsize=8.4, color=NAVY, pad=4)
        for spine in ax.spines.values():
            spine.set_color("#999999")
            spine.set_linewidth(0.7)

    def rows(ax, ys, widths, x=5):
        for y, w in zip(ys, widths):
            ax.add_patch(Rectangle((x, y), w, 1.1, facecolor="#c9d2da", edgecolor="none"))

    def figbox(ax, x, y, w, h, label="figure"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#f3f0e8",
                               edgecolor=GREY, linewidth=0.7, hatch="///", zorder=3))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
                fontsize=6.4, color="#555555", zorder=4)

    ax = axes[0][0]
    rows(ax, [86, 79, 72], [92, 78, 88])
    rows(ax, [58, 51, 44, 37], [46, 42, 49, 40])
    ax.text(50, 8, "plain text, no image", ha="center", fontsize=6.8, color=ORANGE)

    ax = axes[0][1]
    rows(ax, [88, 81, 74], [90, 76, 84])
    rows(ax, [66, 59, 52, 45], [44, 40, 47, 38])
    figbox(ax, 22, 8, 56, 26)

    ax = axes[1][0]
    rows(ax, [88, 81, 74], [92, 78, 88])
    rows(ax, [66, 59, 52, 45], [44, 40, 47, 38])
    figbox(ax, 56, 8, 38, 46, "figure\n(separate file)")

    ax = axes[1][1]
    figbox(ax, 56, 52, 38, 42)
    rows(ax, [88, 81, 74], [46, 47, 44])
    rows(ax, [44, 37, 30], [90, 84, 88])
    rows(ax, [22, 15, 8], [42, 39, 45], x=6)

    fig.tight_layout(w_pad=1.2, h_pad=1.4)
    save(fig, "fig2_formats.png")


def fig_corpus():
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 3.6))

    ax = axes[0][0]
    subjects = ["Biology", "Chemistry", "Physics", "BGS"]
    corpus = [592, 577, 343, 39]
    sample = [52, 51, 30, 3]
    ypos = list(range(len(subjects)))[::-1]
    ax.barh([y + 0.19 for y in ypos], corpus, height=0.34, color=NAVY, label="Collection (n=1,551)")
    ax.barh([y - 0.19 for y in ypos], sample, height=0.34, color=ORANGE, label="OCR sample (n=136)")
    ax.set_yticks(ypos)
    ax.set_yticklabels(subjects, fontsize=7.2)
    ax.set_xlabel("items", fontsize=7.0)
    ax.tick_params(axis="x", labelsize=6.6)
    ax.legend(fontsize=6.2, frameon=False, loc="lower right")
    ax.set_title("(a) Subject allocation", fontsize=8.2, color=NAVY)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    ax = axes[0][1]
    keys = ["A", "B", "C", "D"]
    vals = [30.2, 36.4, 22.6, 10.8]
    ax.bar(keys, vals, color=[STEEL, NAVY, STEEL, GREY], width=0.6)
    ax.axhline(25, color=ORANGE, linewidth=1.0, linestyle=(0, (4, 3)))
    ax.text(1.42, 26.6, "uniform", ha="left", fontsize=6.2, color=ORANGE)
    ax.set_ylim(0, 44)
    ax.set_ylabel("share of key (%)", fontsize=7.0)
    ax.tick_params(labelsize=6.6)
    ax.set_title("(b) Answer-key distribution", fontsize=8.2, color=NAVY)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for i, v in enumerate(vals):
        ax.text(i, v + 1.3, "%.1f" % v, ha="center", fontsize=6.2)

    ax = axes[1][0]
    stages = ["Questions", "Distinct\nfigures", "Reference\nsample", "Scoreable"]
    counts = [1551, 401, 136, 126]
    colours = [NAVY, STEEL, ORANGE, "#6f8f6b"]
    bars = ax.barh(list(range(len(stages)))[::-1], counts, color=colours, height=0.55)
    ax.set_yticks(list(range(len(stages)))[::-1])
    ax.set_yticklabels(stages, fontsize=6.8)
    ax.set_xlim(0, 1800)
    ax.tick_params(axis="x", labelsize=6.4)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for b, v in zip(bars, counts):
        ax.text(v + 30, b.get_y() + b.get_height() / 2, "{:,}".format(v),
                va="center", fontsize=6.2)
    ax.set_xlabel("count", fontsize=7.0)
    ax.set_title("(c) Sampling path", fontsize=8.2, color=NAVY)

    ax = axes[1][1]
    labels = ["ok", "partial", "exclude", "unreadable", "missing"]
    vcounts = [113, 13, 4, 3, 3]
    palette = ["#6f8f6b", STEEL, GREY, "#b08080", "#b08080"]
    bars = ax.bar(labels, vcounts, color=palette, width=0.6)
    ax.tick_params(labelsize=6.4)
    ax.set_ylim(0, 132)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for b, v in zip(bars, vcounts):
        ax.text(b.get_x() + b.get_width() / 2, v + 3, str(v), ha="center", fontsize=6.2)
    ax.set_ylabel("figures", fontsize=7.0)
    ax.set_title("(d) Reference verdicts (n=136)", fontsize=8.2, color=NAVY)

    fig.tight_layout(w_pad=1.6, h_pad=1.5)
    save(fig, "fig3_corpus.png")


if __name__ == "__main__":
    fig_pipeline()
    fig_formats()
    fig_corpus()
    for name in sorted(os.listdir(OUT)):
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")
