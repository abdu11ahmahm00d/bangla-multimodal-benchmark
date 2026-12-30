# BVQA (Bhuyan et al., IEEE Access 2025) — study note

**Source.** Repo: `https://github.com/eftekhar-hossain/Bengali-VQA`. Paper: *BVQA: Connecting
Language and Vision Through Multimodal Attention for Open-Ended Question Answering*,
IEEE Access 13 (2025), 27570–27586, DOI `10.1109/ACCESS.2025.3540388`, CC BY.
Semantic Scholar records 13 citations (checked 2026-12-01). Facts below come from the
repository README, `Scripts/mcran.py`, `requirements.txt`, `download_dataset.sh`, the
Crossref record and the Semantic Scholar abstract. Where the paper reports a number that
is not in the repo, it is not quoted here.

## What they built

A large Bengali VQA dataset and a trained model for it.

- **Dataset:** about **17,800 open-ended QA pairs** generated from human-annotated captions
  of about **3,500 images**. The README states explicitly that the image was *not* used to
  prompt the LLM; the caption was the context. Questions are grouped into **yes/no,
  counting, other**. Train/validation/test are Excel files with columns `filename`,
  `questions`, `answers`, `enc_answers`, `category`; the dataset is a Google Drive download.
- **Model:** **MCRAN**, a supervised multimodal classifier. Image encoder:
  `google/vit-base-patch16-224-in21k`. Text encoder: `sagorsarker/bangla-bert-base`.
  Two cross-attention representations (ICAR, TCAR) plus a token-level MMAR are fused by a
  gated unit and a transformer encoder. Questions are truncated to **15 tokens**; the
  output head has **140 classes** (`enc_answers`), i.e. open-ended answers are handled as
  classification into a fixed answer vocabulary.
- **Training:** PyTorch 2.4, batch 16, Adam, cross-entropy, linear schedule, early stopping
  with patience 5; example run uses 2 layers, 6 heads, lr 1e-5, 15 epochs; README asks for
  a 16 GB GPU. Ablations cover layer/head counts, image encoders (ResNet, ConvNext,
  EfficientNet) and a text encoder (Multilingual DistilBERT). Baselines: Vanilla VQA, MFB,
  MFH, TDA, HAU-VQA, MedVQA, VGCLF and fine-tuned mCLIP.
- **Reporting:** exact-match accuracy per category and overall. The released training script
  prints no confidence intervals and has no paired contrast.

## Side by side with our project

| Axis | BVQA | Our work |
|---|---|---|
| Task | Open-ended VQA, answered as 140-way classification | Four-option MCQ (A/B/C/D) from figures |
| Source material | ~3,500 images with human captions; questions LLM-generated from captions | 401 NCTB Class 9–10 textbook figures; 1,551 questions written by four students from the figures |
| Visual grounding | Image never shown to the question generator | Question authored while looking at the figure; answer-leak and render verifiers |
| Training | Trains MCRAN end to end; 16 GB GPU | No training; off-the-shelf VLMs, OCR engines and vendor API on an 8 GB GPU |
| Main experiment | Architecture comparison on one VQA set | VMMU-style A/B/C/D format ablation on identical items; OCR diagnostic on 136 figures |
| Metrics | Exact-match accuracy by answer category | Grapheme-level CER/bagCER/WER, F1, BLEU, ANLS, token recall, Wilson CIs, paired bootstrap, output-health and key-independence gates |
| Answer-bias control | Not present in the released code | Key skew reported; G4 key-independence gate; extraction rate separated from accuracy |
| Scale | ~17,800 QA pairs | 1,551 questions; pilot at 200; OCR at 136 |

## How it pertains to us

**1. It is the closest published Bangla multimodal neighbour and must be cited.** Our
"first Bangla benchmark" wording has to be precise. BVQA already provides a large Bengali
VQA dataset with a model and a published accuracy table. What is novel here is narrower and
defensible: the **first Bangla benchmark to run VMMU's four-format ablation**, plus an OCR
diagnostic that separates figure reading from page transcription. Say that, not "first
Bangla multimodal dataset".

**2. Their data-generation choice is an argument for one of our planned analyses.** They
generated questions from captions *without showing the image to the LLM*. That makes
text-sufficiency a live risk: a question can be fluent, grammatical and answerable from the
caption while requiring no visual evidence at all. Our ticket **T-002 (label 200 questions
image-required vs text-sufficient)** is exactly the control that would test this failure
mode. It is the strongest reviewer-facing reason to keep that analysis in the paper: it
generalises beyond our own corpus and speaks directly to how a prominent Bengali VQA set
was built. Frame it as a methodological caution, not as a criticism of their results.

**3. The two result tables are not comparable baselines for each other.** Their 140-class
answer space and exact-match scoring measure a different thing from our four-letter MCQ
accuracy or our grapheme-level OCR scores. Do not put BVQA's accuracy in our leaderboard as
a baseline row. Cite it qualitatively: it establishes that Bengali VQA is an active task,
that supervised fusion models and mCLIP-style baselines exist, and that the community has
used LLM-generated questions from captions.

**4. Their architecture explains why figure reading matters.** ViT at 224 px plus a 15-token
question limit is a poor fit for dense textbook diagrams whose Bangla labels are small and
scattered. Our region diagnostic found local VLMs recovering about 65% of figure tokens but
only about 5.5% of question tokens, while page engines do the reverse. That is a concrete
mechanism for why a model trained on caption-derived VQA would struggle on our figures, and
it motivates the OCR diagnostic as a prerequisite before any VQA accuracy claim.

**5. Their evaluation habits are worth borrowing; their scoring is not.** Category-wise
reporting is already in our analysis (subject and visual-type slices). The ablation
discipline over layers, heads and encoders is a model paper's concern, not ours, but the
baseline list is useful related-work vocabulary. We should keep our stronger protocol:
paired per-item contrasts, confidence intervals, duplicate-run consistency, key
independence, and explicit degeneracy classes. A single exact-match number per category
cannot show whether a format contrast is real.

**6. A concrete extension, if the instructor wants an experiment.** The four-format
apparatus is model-agnostic: any VQA model that accepts an image and a question can be run
on A/B/C/D. If MCRAN weights were available, running it on our 200-question MCQ set would
require adapting the 140-class head to four options, so it is not a drop-in baseline.
A cheaper and cleaner study is to apply our **image-required labelling** and our
**figure-only/page reference split** to a sample of BVQA items: that would quantify how much
of a caption-generated VQA set is actually visual. It needs their dataset, not our labels.

## Caveats on this note

No headline accuracy numbers from the paper are quoted: the released code prints them at
runtime and the full text was not retrievable from this session. The citation count is a
live Semantic Scholar value. The description of BVQA's image source stops at "human-annotated
captions" — the underlying image collection is not named in the README.

## Recommended action

Add BVQA to `papers/NOTES.md` and to the related-work paragraph with the DOI, one sentence
on the 17,800-pair caption-generated dataset, one sentence on MCRAN, and one sentence
positioning our contribution. Tighten any "first Bangla benchmark" claim to "first Bangla
benchmark to run the VMMU four-format ablation". Keep T-002 in scope and explicitly connect
it to caption-only question generation.
