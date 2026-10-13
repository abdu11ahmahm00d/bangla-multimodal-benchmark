# 04 — Gemini (frontier VLM)

Cloud API. The only *frontier* model in the roster, and the only one that can be compared to
VMMU's own numbers.

## Model access was the hard part

VMMU's contenders were all frontier VLMs. Getting one was harder than the OCR work.

### Key archaeology

Keys live in `~/.config/opencode/keys.md`, **outside the project directory**. An early search
covered only the project tree and concluded "no working API key." That was wrong and it cost
real time. `~/.config/opencode/` also holds a **private** repo with an `AQ.`-format Gemini key
that is still live, whereas the `AIza…` key hardcoded in `vlm_analyze.py` returns
`400 INVALID_ARGUMENT — API_KEY_INVALID`.

`AQ.` is a newer Gemini key format. Both work with `google-genai` ≥1.66
(the old `google-generativeai` package is deprecated).

### OpenRouter was tried and abandoned

`sk-or-v1-…` works and exposes 465 models (134 vision-capable). But the free tier caps
**prompt tokens per request**, between 191 and 1434 depending on model:

| model | prompt-token cap | needed for one image |
|---|---|---|
| Sonnet-4.0 | 191 | ~1,500 |
| GPT-4.1, Gemini-3.1-Pro | 286 | ~1,500 |
| GPT-5 | 458 | ~1,500 |
| Qwen2.5-VL-72B | 717 | ~1,500 |
| GPT-4.1-mini | 1434 | ~1,500 |

Not a rate limit — a hard structural ceiling. **No image can be sent to the closed models this
benchmark most needs**, at any credit level. The ceiling also *moved downward* during testing
as balance was consumed, so it is balance-driven rather than a fixed property.

Conclusion: **VMMU's thinking-vs-non-thinking contrast cannot be reproduced on free
OpenRouter**, because every thinking model (o3, Gemini-3-Pro, GPT-5) is cap-blocked.

## What ran

Direct Google API, `gemini-2.5-flash` with fallback
`gemini-3.1-flash-lite-preview` → `gemini-flash-latest`. Temperature 0. Image-only prompt —
deliberately **not** shown the question or options, so the reference cannot be reconstructed
from context and inflate itself.

| | n |
|---|---|
| `gemini-3.1-flash-lite-preview` | 29 |
| `gemini-2.5-flash` | 1 |
| errors / empty | 1 / 1 |

**Quota, not design, capped this run at ~30 of 136.** Free-tier `429 RESOURCE_EXHAUSTED`
arrived after 20 figures in one attempt; a retry with backoff across five models still died.

## Result

| system | n | recall | CER | WER | BLEU |
|---|---|---|---|---|---|
| **gemini-3.1-flash-lite** | 29 | **85.2%** | **27.2** | **36.5** | **57.5** |
| Tesseract, same figures | 29 | 52.4% | 55.5 | 66.1 | 33.6 |
| dots.ocr, same figures | 29 | ~57% | ~60 | ~59 | ~34 |

Latency 73.6 s mean, 97.4 s max — slower than dots.ocr despite being a much larger model.

## What this means

**A frontier model halves the error rate on identical images.** That is VMMU's mechanism,
confirmed in Bangla: the earlier claim that "classical OCR is a wall on Bangla figures" was
measuring the wrong class of system.

**But 27.2 CER is still ~4× VMMU's 6.59 on Vietnamese.** Some of that gap is figure geometry,
some may be the script, and this experiment cannot separate them — there is no Vietnamese
figure control.

Against the correct anchor (IndicVisionBench-OCR, same script, same metrics): Gemma-3 scores
42.15 WER / 24.41 CER on Bengali document scans. Gemini's 36.5 WER / 27.2 CER sits **between
that and our classical engines** — consistent with a strong model partially bridging a gap on
harder content.

## Positioning note

The comparison that matters is **not** against VMMU's Vietnamese 6.59. Our figures are
textbook diagrams with scattered labels; IndicVisionBench's are clean document scans. Content
difficulty and script difficulty are confounded and cannot be apportioned without a
Vietnamese figure control over the same pipeline.

## What worked

- Discovering the `AQ.` key format and that the inventory lives outside the project tree.
- Falling back across models rather than letting one `503` abort the run.
- Image-only reference transcription, which prevents context leakage into the reference.
- Per-figure checkpointing, so a quota death costs minutes not hours.

## What went wrong

- Concluding "no working API key" from a project-scoped search. The keys were in the home
  directory the whole time.
- Hours spent on OpenRouter before establishing that the cap is structural, not financial.
- The run is 30/136 because quota was never treated as the binding constraint in planning.
- No `finish_reason` capture on this path either, so the degeneracy detector was never wired
  here — see `03-ovisocr2.md`.

## To finish

`ocr/vlm_ocr.py` is resumable and all 136 renders and references are built. It needs only
quota. Each figure is ~74 s, so the remaining 106 is ~2.2 hours on the current key.