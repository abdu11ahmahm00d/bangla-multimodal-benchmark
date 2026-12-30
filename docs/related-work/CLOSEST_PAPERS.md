# Which related work is closest to ours

## Was BVQA among the downloaded papers?

No. `papers/bengali-vqa-2025.pdf.pdf` is **not** the Bhuyan/Hossain BVQA paper. Its first
page is *Bangla-Bayanno: A 52K-Pair Bengali Visual Question Answering Dataset with
LLM-Assisted Translation Refinement* (Hasan et al.), and its SHA-256 prefix `f005ae0b…`
is identical to `papers/bangla-bayanno-2025.pdf.pdf`. `papers/NOTES.md` §5 already records
this: the download skill returned Bangla-Bayanno under the requested `bengali-vqa-2025`
filename, and the real BengaliVQA (Hasan 2025) is a Mendeley dataset, not an arXiv paper.

The related-work table in `papers/NOTES.md` does list "BVQA (IEEE Access 2025), 17,800 Q",
but without a local PDF or a read note. The study in `BVQA-study.md` therefore adds coverage
rather than repeating what was already read. Also note the corpus inventory in NOTES.md
claims nine papers; there are eight unique PDFs, because one of the nine files is that
duplicate.

## Ranking by closeness to this project

Closeness is measured against the three things this project actually does: the VMMU
four-format ablation, the 136-figure OCR diagnostic, and the evidence about Bangla VQA
being translated from English.

### 1. VMMU — the target itself (`2508.13680v4.pdf`)

Not a "related" paper; it is the experiment being reproduced. Four representations A–D,
the OCR diagnostic that motivates them, the secondary analyses, and the claimed
open-source embedded-text failure. Everything in our design traces to it. Nothing else is
this close.

### 2. IndicVisionBench (2025) — closest on the OCR arm

Same metrics as ours (CER, WER, ANLS-word/character, BLEU; RIBES recommended for Indic),
Bengali OCR results, and the same degenerate-output problem — their LLaMA-4 repetition to
max length is our empty/runaway class. 876 images across 10 languages, on cleaner document
text than our scattered diagram labels. `papers/NOTES.md` actions 2–5 all rest on it.
**Closer to our work than BVQA.**

### 3. BanglaVerse (2026) — closest on native-Bangla VLM evaluation

Native cultural content, 1,152 images and ~32.2K artifacts, and the same model families we
run (Qwen3-VL-8B, Gemma-3 4B/12B/27B). Its finding that standard-Bangla-only evaluation
overestimates capability is the citation behind our scoping decision. **Closer than BVQA.**

### 4. ChitroJera (ECML PKDD 2025) — closest on the novelty argument

Table 1 states that prior Bangla VQA datasets are built on English VQA images and
translated questions. It is the authoritative support for our contribution claim and the
translation-caveat argument. Its own task is WH questions, not MCQ, and it has no format
ablation. **Closer than BVQA for positioning; comparable on task type.**

### 5. BVQA (IEEE Access 2025) — closest on "Bengali VQA dataset + trained model"

17,800 open-ended pairs generated from captions without the image, and MCRAN, a supervised
ViT + BanglaBERT fusion model. It is the only trained-model paper in the set, so it matters
if the instructor's work involves training rather than benchmarking. Its caption-only
generation is the motivation for our T-002 image-required control. It has no MCQ, no format
ablation, no OCR diagnostic, no CIs in the released code. Roughly tied with Bangla-Bayanno
on task similarity, but more useful methodologically.

### 6. Bangla-Bayanno (2025) — scale and translation comparator

52,650 QA pairs over ~4,750 images with LLM-assisted translation refinement. Largest
Bangla VQA set; useful for the scale comparison and for the translation trap, not for any
method to borrow. **Less close than BVQA on method, closer on dataset scale.**

### 7. M3-VQA (ACL 2026) — protocol analogue

16 MLLMs under no-knowledge / gold-evidence / retrieval settings. Relevant to our
evidence-grounded analysis design, not to the main ablation or OCR arm.

### 8. LinguaMark (2025) — peripheral

6,875 image-text pairs, 11 languages, bias/relevancy/faithfulness metrics. Only useful if
a non-MCQ comparability check is added.

### 9. Bengali LLM evaluation (2025) — peripheral

Text-only multilingual Bengali evaluation; no vision component.

### 10. Bengali-Loop (2026) — unrelated

Bangla ASR and diarisation. Infrastructure context for the language, not multimodal QA.

## Bottom line

For the paper as it stands, the shortlist to read closely is **VMMU, IndicVisionBench,
BanglaVerse, ChitroJera** — all four are closer to our contribution than BVQA is. BVQA
enters at number five, and its value is specific: it supplies the trained-model comparison
and the caption-only generation caution. If the instructor's own work is a trained Bengali
VQA model rather than a benchmark, BVQA moves up to second, behind VMMU.
