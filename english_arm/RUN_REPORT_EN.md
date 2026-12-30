# English-arm run report — Split-MM BN vs EN, n=136 (VMMU §4.4 replication)

Started 2026-12-27. Package: `english_arm/` (`PROTOCOL.md`, `run_split.py`,
`score.py`). Every run uses `--arm both`, temperature 0, `max_tokens` 256,
thinking off, 136 items per arm, one llama-server at a time on port 8085.

**EN caveat (applies to every EN number in this file):** the English question
and option text is machine-translated (`gemini-2.5-flash` 120 items,
`gemini-3.1-flash-lite-preview` 16 items) and is **not human-verified**. Text
inside the figure stays Bangla in both arms. Majority-class (B) baseline is
39.0% and is quoted beside every accuracy.

## Plan

1. Qwen3.5-4B is already on disk (`D:\llms\chat\qwen3.5-4b-hauhaucs\`).
   Run it first.
2. Then, in order: Qwen3-VL-8B, Gemma-4-E4B, Nanonets-OCR2-3B, LFM3-VL-2B,
   dots.ocr, OvisOCR2. For each: download GGUF + mmproj from HuggingFace to
   `D:\llms\vision\<name>\`, serve on GPU with llama.cpp, run both arms,
   verify 136/136 per arm and zero error records, score, record metrics here,
   delete the downloaded weights, repeat.
3. Hosted: Gemini 3.1 Flash Lite (Google AI Studio key, direct
   OpenAI-compatible endpoint) and DeepSeek V4.1 Flash (OpenRouter key), if
   API access works.

## Results table — Split-MM MCQ accuracy (n=136 per arm)

EN numbers are machine-translated, not human-verified. Δ = EN − BN in points.
Wilson 95% CI is for accuracy over all 136 items.

| Model | Backend | BN acc % (95% CI) | EN acc % (95% CI) | Δ pp | BN extr % | EN extr % | Flips (both right / BN only / EN only / both wrong) |
|---|---|---|---|---|---|---|---|
| Gemini 3.1 Flash Lite | hosted, Google AI Studio direct | 96.32 [91.7, 98.4] | 89.71 [83.5, 93.8] | −6.62 | 97.1 | 91.9 | 121 / 10 / 1 / 4 |
| Qwen3.5-4B | local llama.cpp, GGUF Q4_K_M | 62.50 [54.1, 70.2] | 68.38 [60.2, 75.6] | +5.88 | 67.6 | 71.3 | 69 / 16 / 24 / 27 |
| Qwen3-VL-8B | local llama.cpp, GGUF Q4_K_M | 83.82 [76.7, 89.1] | 81.62 [74.3, 87.2] | −2.21 | 93.4 | 91.9 | 102 / 12 / 9 / 13 |
| Nanonets-OCR2-3B | local llama.cpp, GGUF Q4_K_M | 32.35 [25.1, 40.6] | 76.47 [68.7, 82.8] | +44.12 | 44.1 | 97.1 | 41 / 3 / 63 / 29 |
| Gemma-4-E4B | local llama.cpp, GGUF Q4_K_M | 47.79 [39.6, 56.1] | 34.56 [27.1, 42.9] | −13.24 | 57.4 | 44.1 | 40 / 25 / 7 / 64 |
| LFM3-VL-2B | local llama.cpp, GGUF Q4_K_M | 52.21 [43.9, 60.4] | 74.26 [66.3, 80.9] | +22.06 | 99.3 | 100.0 | 63 / 8 / 38 / 27 |
| OvisOCR2 | local llama.cpp, GGUF Q4_K_M | 2.94 [1.1, 7.3] | 5.15 [2.5, 10.2] | +2.21 | 13.2 | 21.3 | 2 / 2 / 5 / 127 |

### Blocked / not run

| Model | Reason |
|---|---|
| DeepSeek V4.1 Flash | No API access. There is no DeepSeek key in `secrets_loader.py`. OpenRouter lists `deepseek/deepseek-v4.1-flash`, but the OpenRouter key returns HTTP 402 Payment Required. |
| dots.ocr | **Correct diagnosis: not a build regression — the model declines the Split-MM MCQ prompt.** Re-run with the exact canonical flags from `research notes/02-dots-ocr.md` (`-ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 32768 -n 4096 -np 1 --jinja --temp 0`) and the same weights: on its canonical input the model works — `formats/integrated_mm` page render + `Use OCR mode to extract the text from the image.` returns the question and four options (556 prompt / 136 completion tokens, 11.4 s). On the English-arm input (Split-MM: bare source figure crop + question text) it returns `finish_reason=stop` with **2 completion tokens and empty content** on every image tried: 6 native figure crops, 3 LANCZOS-upscaled crops (x2–x5, up to 1544×260), a padded 1000×1000 canvas, the text-in-image format-B render, the BN and EN integrated pages with the harness prompt, the official `Extract the text content from this image.`, and the official `<\|img\|><\|imgpad\|><\|endofimg\|>` prefix. It also cannot answer MCQs at all: a short "Answer with one letter" prompt on the EN page gives the 2-token EOS, on the BN page it transcribes the option lines, and OCR mode only transcribes. This is a document-OCR/layout engine outside the MCQ task; its canonical Bangla row is page (D) input, which the English-arm Split-MM protocol does not use. Two-stage test, 2026-12-28: OCR the page render with the canonical OCR prompt, then feed that transcript back to the same model with the harness MCQ prompt - OCR output is complete in all 8 probe items (4 BN at 85-354 tokens, 4 EN at 25-80 tokens, e.g. the EN page transcribes the question and all four options verbatim), but every stage-2 call returns `finish_reason=stop` with 2 completion tokens and empty content. So it declines the MCQ instruction in every modality, not only on figure crops. Probe files: `english_arm/results/dotsocr2probe_{bn,en}.json`, script `english_arm/dots_transcribe_qa.py`, server log `english_arm/reports/logs/dots-ocr-diagnostic.log.err`. Full 136-item run not started (no signal at probe). No score recorded; weights deleted. |

## OCR results — English arm (canonical, n=136, page input)

English-arm OCR list, separate from the Bangla canonical OCR table
(`ocr/OCR_TABLE.md`) and not a Split-MM row. Four systems are measured on the
English page render `formats_en/integrated_mm`:

- **DeepSeek V4.1 Flash** — the missing Bangla-table model, run as its own
  Freebuff session (model default; the paid tier is not unlocked). The agent
  read each page image with its own vision (batches of 4, no OCR library, no
  external model, no reference or question text files) and appended one line
  per item to `ocr/deepseek-v4.1-flash_en_page_hyp.jsonl`; n=136, 0 errors,
  0 empty, 25m36s (29 min of Freebuff hours). Its Bangla canonical row is
  figure-crop input, so the EN page row is an EN-arm page measurement, not a
  paired BN/EN page diff.
- **dots.ocr** — declines the MCQ prompt in every modality, so it is evaluated
  on its canonical task, page-input OCR. Same weights
  (`mradermacher/dots.ocr-GGUF` Q4_K_M + mmproj Q8_0), prompt
  (`Use OCR mode to extract the text from the image.`), decoding (temp 0,
  `max_tokens` 2048). n=136, 0 errors, 0 empty, 0 runaway, all
  `finish_reason=stop`, median 5.7 s/item (929 s total). Weights deleted after
  the run.
- **Tesseract `ben+eng`** — `--psm 11` (Tesseract 5.5.0, `~/.opencode/tessdata`).
- **RapidOCR** — `rapidocr_onnxruntime`, default ONNX models.

All four scored with the same code path (`full_table.score`). Every row is the
mean over the 136 items; all ran 136/136 with 0 errors, 0 empty. The EN page
reference `ocr/ocr_page_reference_en.json` is the English question + labelled
options + the unchanged Bangla figure text (same asymmetry as the Split-MM
arm). The two reference sets are different tasks and are reported separately,
as in the Bangla table.

| System | Reference | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | figure-only (table A) | 136 | EN page (D) | 72.4 | 33.4 | 867.3 | 13.8 | 503.3 | 16.8 | 4.3 | 4.2 |
| Tesseract `ben+eng` | figure-only (table A) | 136 | EN page (D) | 25.1 | 12.6 | 861.7 | 43.7 | 500.7 | 4.5 | 0.0 | 0.0 |
| RapidOCR | figure-only (table A) | 136 | EN page (D) | 16.6 | 10.6 | 804.8 | 50.9 | 388.7 | 4.3 | 0.4 | 0.4 |
| dots.ocr | figure-only (table A) | 136 | EN page (D) | 20.0 | 9.7 | 858.1 | 51.8 | 467.1 | 4.5 | 0.9 | 1.6 |
| DeepSeek V4.1 Flash | full page (table B) | 136 | EN page (D) | 91.8 | 91.7 | 9.3 | 4.3 | 13.9 | 86.5 | 86.9 | 91.1 |
| dots.ocr | full page (table B) | 136 | EN page (D) | 74.7 | 80.4 | 29.0 | 19.4 | 33.0 | 63.8 | 59.6 | 67.2 |
| Tesseract `ben+eng` | full page (table B) | 136 | EN page (D) | 71.2 | 72.6 | 31.8 | 17.1 | 45.3 | 56.7 | 41.2 | 61.7 |
| RapidOCR | full page (table B) | 136 | EN page (D) | 54.4 | 61.9 | 31.0 | 21.3 | 52.5 | 52.1 | 28.4 | 64.3 |

- DeepSeek V4.1 Flash is the best EN-page transcriber: full-page F1 91.7,
  bagCER 4.3, WER 13.9, ANLS-C 91.1; question-token recall 99.4%. It keeps the
  Bangla figure text (figure-token recall 72.4% mean / 83.3% median; 102/136
  transcripts contain Bangla). On the figure-only reference its F1 (33.4) is
  diluted by the English question/options it emits (page input), not by
  figure misses; its BagCER 13.8 is the best of the four.
- dots.ocr transcribes the English question and options almost completely
  (question-token recall 98.9%) but reads only part of the Bangla figure text
  (figure-token recall 20.0%; 23/136 transcripts contain any Bangla at all,
  median figure-token recall 0.011).
- Tesseract `ben+eng` keeps the Bangla figure script (figure-token recall
  25.1%; 88/136 transcripts contain Bangla) but loses on full-page
  transcription (F1 72.6 vs dots.ocr 80.4, WER 45.3 vs 33.0).
- RapidOCR emits no Bangla at all on EN pages (0/136 transcripts contain any
  Bangla; figure-token recall 16.6%) and still reads about half the English
  page (Recall 54.4%, F1 61.9%). Bangla-only dropouts are cheap on the
  figure-only reference (CER-seq ~805) but visible in the full-page F1.
- Reference caveat: English question/options are machine-translated (not
  human-verified); figure text stays Bangla in both arms.
- Figure-crop rows stay the Bangla canonical ones: the crops are byte-identical
  across arms and the figure-only reference is shared, so there is no separate
  EN figure-crop result. A redundant re-run on the crops reproduced the
  Bangla rows within run noise (Tesseract F1 32.5, CER-seq 70.3 vs 71.5;
  RapidOCR F1 27.5 vs 27.9, 126 vs 122 nonempty).
- Files: `ocr/dots_ocr_en.py`, `ocr/ocr_en_cli.py`,
  `ocr/ocr_en_cli_run.json`, `ocr/ocr_en_cli_scores.json`,
  `ocr/dots_ocr_en_run.json`, `ocr/dots_ocr_en_scores.json`,
  `ocr/deepseek-v4.1-flash_en_page_hyp.jsonl`,
  `ocr/deepseek-v4.1-flash_en_page_run.json`,
  `ocr/deepseek-v4.1-flash_en_page_scores.json`, `ocr/score_en_deepseek.py`;
  server log `reports/logs/dots-ocr-en-page.log.err`.

## Harness notes that apply to every run

- **Extractor fix.** The Split-MM prompt asks the model to answer in
  `{{Z}}` form. The vendored `extract_answer.py` did not parse double curlies,
  so the first Gemini responses extracted 0%. Added a `{{X}}` pattern to both
  `english_arm/extract_answer.py` and `eval/extract_answer.py` (identical
  copies) and added 5 cases to `eval/test_extract.py` (43/43 pass). Stored
  raw text was re-scored with `english_arm/reextract.py`, so every run uses
  the same extractor.
- **Retries.** `english_arm/retry_errors.py` removes `error:` records so
  `run_split.py` retries only those ids. `VLM_SLEEP` (default 0) adds an
  optional throttle for hosted rate limits.
- **Context.** 136 items per arm, temperature 0, `max_tokens` 256, thinking
  off (`chat_template_kwargs.enable_thinking=false`), one llama-server at a
  time on port 8085. Hits on the token cap are recorded as `length` and count
  as wrong in accuracy-all, visible in extraction rate.
- **GPU.** GTX 1080 8 GB. Under sustained load it sits at 87–90 °C and
  throttles (SM clock drops to ~300–1400 MHz, ~5–7 tok/s vs ~31 tok/s when
  cool). This slows the local runs; it does not change the outputs.

## Per-model run cards

### Qwen3.5-4B (local)

- Weights: already on disk before this run, not downloaded here:
  `D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf`
  (2.71 GB) + `mmproj-qwen3.5-4b-BF16.gguf` (0.68 GB). Community finetune of
  Qwen3.5-4B, not the official base; label it as such. Kept on disk (not mine
  to delete).
- Launch line:
  `llama-server.exe -m D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf --mmproj D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -np 1 --jinja --temp 0 --host 127.0.0.1 --port 8085`
  (CUDA build `llama-cuda-new2`, b12855). VRAM used at load ≈ 3.4 GB of the
  8 GB card; 6.2 GB free with the chat/embedding servers resident.
- Run: 136/136 in both arms, 0 error records, no retries. Median 31 s/item
  BN; generation ran at 5–8 tok/s because the GPU was thermal-throttled
  (87–90 °C, SM clock 0.3–1.4 GHz). Truncated at the 256-token cap: 50 BN,
  50 EN — the model writes long explanations before the letter.
- Extraction: BN 92/136 (67.6%), EN 97/136 (71.3%). Accuracy over extracted:
  BN 92.39%, EN 95.88%.
- Paired: BN 62.50% [54.1, 70.2], EN 68.38% [60.2, 75.6], Δ **+5.88 pp**;
  flips: both right 69, BN-only right 16, EN-only right 24, both wrong 27.
  Majority baseline 39.0%. This model gains from English text, the opposite
  sign to VMMU's mean −2.30 pp; the truncation/extraction gap is the caveat.
- Result files: `results/qwen3.5-4b-hauhaucs_{bn,en,paired}.json`; server log
  `reports/logs/qwen3.5-4b-server.log`, run log
  `reports/logs/qwen3.5-4b-run.log`.

### Qwen3-VL-8B (local)

- Weights: downloaded to `D:\llms\vision\qwen3vl-8b\` (`Qwen3-VL-8B-Instruct-Q4_K_M.gguf` + `mmproj-F16.gguf`); weights deleted after the run to free disk (results and report kept).
- Backend: local llama.cpp (CUDA build `llama-cuda-new2`) on port 8085; model id `qwen3vl-8b`; temperature 0, `max_tokens` 256, thinking off (`chat_template_kwargs.enable_thinking=false`), `n_ctx_slot = 4096`.
- Run: 136/136 in both arms, 0 error records, no retries. Median ~14.7 s/item BN, ~12.5 s/item EN. Truncated at the 256-token cap: 11 BN, 15 EN.
- Extraction: BN 127/136 (93.4%), EN 125/136 (91.9%). Accuracy over extracted: BN 89.76%, EN 88.80%.
- Paired: BN 83.82% [76.7, 89.1], EN 81.62% [74.3, 87.2], Δ **−2.21 pp**; flips: both right 102, BN-only right 12, EN-only right 9, both wrong 13. Majority baseline 39.0%. Sign and magnitude match VMMU's mean −2.30 pp (English text hurts); the truncation/extraction gap is the caveat.
- Result files: `results/qwen3vl-8b_{bn,en,paired}.json`; server log `reports/logs/qwen3vl-8b-server.log`, run log `reports/logs/qwen3vl-8b-run.log`.

### Nanonets-OCR2-3B (local)

- Weights: `mradermacher/Nanonets-OCR2-3B-GGUF` → `D:\llms\vision\nanonets-ocr2-3b\`: `Nanonets-OCR2-3B.Q4_K_M.gguf` (1.80 GB) + `Nanonets-OCR2-3B.mmproj-Q8_0.gguf` (0.79 GB). Downloaded in the earlier session; weights deleted after the run to free disk (results and report kept).
- Launch line:
  `llama-server.exe -m D:\llms\vision\nanonets-ocr2-3b\Nanonets-OCR2-3B.Q4_K_M.gguf --mmproj D:\llms\vision\nanonets-ocr2-3b\Nanonets-OCR2-3B.mmproj-Q8_0.gguf -ngl 99 -c 8192 --jinja --temp 0 --host 127.0.0.1 --port 8085`
  (CUDA build `llama-cuda-new2`); ~5.5 GB VRAM resident under load.
- Run: 136/136 in both arms, 0 error records, no retries. Median 2.0 s/item EN (fast small model). Truncated at the 256-token cap: 0 BN, 0 EN.
- Extraction: BN 60/136 (44.1%), EN 132/136 (97.1%). Accuracy over extracted: BN 73.33%, EN 78.79%. The low BN extraction is the model, not the harness: as an OCR-style model it often replies with free text/labels the extractor cannot map to a letter in Bangla, while the same items extract cleanly in English.
- Paired: BN 32.35% [25.1, 40.6], EN 76.47% [68.7, 82.8], Δ **+44.12 pp**; flips: both right 41, BN-only right 3, EN-only right 63, both wrong 29. Majority baseline 39.0%. BN accuracy sits below the majority baseline and the EN/BN gap is the largest of the arm — consistent with its weak Bangla instruction following in the canonical OCR table (figure-crop F1 40.9).
- Result files: `results/nanonets-ocr2-3b_{bn,en,paired}.json`; server log `reports/logs/nanonets-ocr2-3b-server.log`, run log `reports/logs/nanonets-ocr2-3b-run.log`.

### Gemini 3.1 Flash Lite (hosted)

- Model id: `gemini-3.1-flash-lite-preview`; endpoint
  `https://generativelanguage.googleapis.com/v1beta/openai` (Google AI Studio
  key from `secrets_loader.py`, never written to disk).
- Command: `VLM_MODEL=gemini-3.1-flash-lite-preview VLM_RUN_NAME=gemini-3.1-flash-lite-preview VLM_BASE_URL=... VLM_API_KEY=... py -X utf8 english_arm/run_split.py --arm both`.
- First pass: 136/136 both arms, 9 HTTP 429 records (3 BN, 6 EN). Retried
  with `retry_errors.py` + `VLM_SLEEP=2`: 9/9 recovered, 0 errors.
- Truncated at 256 cap: BN 4, EN 13. Extraction BN 132/136 (97.1%), EN
  125/136 (91.9%).
- Paired: BN 96.32% [91.7, 98.4], EN 89.71% [83.5, 93.8], Δ −6.62 pp;
  flips: both right 121, BN-only right 10, EN-only right 1, both wrong 4.
  Accuracy over extracted: BN 99.24%, EN 97.60%. Majority baseline 39.0%.
- Result files: `results/gemini-3.1-flash-lite-preview_{bn,en,paired}.json`.

### Gemma-4-E4B (local)

- Weights: `unsloth/gemma-4-E4B-it-GGUF` → `D:\llms\vision\gemma-4-e4b\`:
  `gemma-4-E4B-it-Q4_K_M.gguf` (4,977,171,584 bytes) + `mmproj-F16.gguf`
  (990,372,672 bytes); weights deleted after the run to free disk (results and
  report kept). The HuggingFace CDN reset the connection roughly every 1 GB, so
  the download needed a `curl -C -` resume loop (7 attempts) to complete.
- Launch line:
  `llama-server.exe -m D:\llms\vision\gemma-4-e4b\gemma-4-E4B-it-Q4_K_M.gguf --mmproj D:\llms\vision\gemma-4-e4b\mmproj-F16.gguf -ngl 99 -c 8192 -np 1 --jinja --temp 0 --host 127.0.0.1 --port 8085`
  (CUDA build `llama-cuda-new2`); ~6.2 GB of the 8 GB card at load, ~6.3 GB
  under load, GPU 90 °C and throttling.
- Thinking off is genuine here, not assumed: the model's chat template reads
  `enable_thinking | default(false)` and only injects `<|think|>` when true, and
  the harness sends `chat_template_kwargs.enable_thinking=false`. The verbose
  replies below are ordinary generation, not a hidden reasoning channel.
- Run: 136/136 in both arms, 0 error records, no retries. Median 16.1 s/item BN,
  18.0 s/item EN. Truncated at the 256-token cap: **72 BN, 92 EN** — the median
  completion for both arms is exactly 256 tokens.
- Extraction: BN 78/136 (57.4%), EN 60/136 (44.1%). Accuracy over extracted:
  BN 83.33%, EN 78.33%. The model answers in Bangla prose and names the letter
  late ("সঠিক উত্তরটি হলো (B)"), so more than half the items end at the cap
  before the letter appears. This is generation style, not a harness fault: the
  same prompt and extractor give 93–97% extraction on Qwen3-VL and Nanonets.
- Paired: BN 47.79% [39.6, 56.1], EN 34.56% [27.1, 42.9], Δ **−13.24 pp**;
  flips: both right 40, BN-only right 25, EN-only right 7, both wrong 64.
  Majority baseline 39.0%. This is the largest negative gap of any model so far
  and it points at the truncation asymmetry rather than at language ability:
  the English arm truncates 20 more items than the Bangla arm, exactly the
  number of extra BN-only wins. Reported as measured (≤256 tokens, protocol
  constant), so the EN number is a floor, not a ceiling, for this model.
- Result files: `results/gemma-4-e4b_{bn,en,paired}.json`; server log
  `reports/logs/gemma-4-e4b-server.log.err`, run log
  `reports/logs/gemma-4-e4b-run.log`.

### LFM3-VL-2B (local)

- Weights: `LiquidAI/LFM3-VL-2B-GGUF` → `D:\llms\vision\lfm3-vl-2b\`:
  `LFM3-VL-2B-Q4_K_M.gguf` (1,099,627,808 bytes) + `mmproj-LFM3-VL-2B-Q8_0.gguf`
  (203,031,872 bytes); weights deleted after the run to free disk (results and
  report kept). Same official file lines used for its canonical OCR-table run.
- Launch line:
  `llama-server.exe -m D:\llms\vision\lfm3-vl-2b\LFM3-VL-2B-Q4_K_M.gguf --mmproj D:\llms\vision\lfm3-vl-2b\mmproj-LFM3-VL-2B-Q8_0.gguf -ngl 99 -c 8192 -np 1 --jinja --temp 0 --host 127.0.0.1 --port 8085`
  (CUDA build `llama-cuda-new2`); ~3.6 GB of the 8 GB card at load.
- Run: 136/136 in both arms, 0 error records, no retries. Median 0.5 s/item in
  both arms (small model, short replies). Truncated at the 256-token cap:
  1 BN, 0 EN — the only model in the arm that essentially never over-runs.
- Extraction: BN 135/136 (99.3%), EN 136/136 (100%). Accuracy over extracted:
  BN 52.59%, EN 74.26%. It answers with a bare letter in `{{X}}` form and nothing
  else, so extraction is as clean as it gets; the difference between the arms is
  the model's Bangla reading, not the harness.
- Paired: BN 52.21% [43.9, 60.4], EN 74.26% [66.3, 80.9], Δ **+22.06 pp**;
  flips: both right 63, BN-only right 8, EN-only right 38, both wrong 27.
  Majority baseline 39.0%. BN sits only ~13 points above the majority baseline
  while EN is 35 points above it, which matches its canonical OCR-table position
  (figure-crop F1 26.3, below RapidOCR on Bangla) — weak Bangla, usable English.
- Result files: `results/lfm3-vl-2b_{bn,en,paired}.json`; server log
  `reports/logs/lfm3-vl-2b-server.log.err`, run log
  `reports/logs/lfm3-vl-2b-run.log`.

### OvisOCR2 (local)

- Weights: `D:\llms\vision\ovisocr2\`: `OvisOCR2.Q4_K_M.gguf` (529,297,696
  bytes) + `mmproj-OvisOCR2-Q8_0.gguf` (115,923,616 bytes); weights deleted
  after the run (results and report kept). No re-quantisation was needed; the
  files match the canonical Bangla run.
- Launch line (canonical flags from `ocr/_start_ovis.py`, only the port moved to
  8085):
  `llama-server.exe -m ...\OvisOCR2.Q4_K_M.gguf --mmproj ...\OvisOCR2.mmproj-Q8_0.gguf -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 16384 -n 4096 -np 1 --jinja --temp 0 --host 127.0.0.1 --port 8085`
  (CUDA build `llama-cuda-new2`, b11976); ~0.8 GB of the 8 GB card.
- Run: 136/136 in both arms, 0 error records, no retries. Median 2.9 s/item in
  both arms. Truncated at the 256-token cap: 55 BN, 50 EN. No empty replies.
- Behaviour: this model does not answer questions from a figure. Its dominant
  output is degenerate: it emits an HTML image placeholder for the detector box
  it would have used (`<img src="images/bbox_0_0_999_999.jpg" />`) and then
  repeats `1` to the token cap, or echoes the option lines and stops. That is
  the same failure mode the canonical Bangla OCR run recorded (BASELINE.md notes
  OvisOCR2's ~62% runaway rate; `ocr/ovisocr2_run.json` has 11 of 34 items that
  are one-character or `## 1` repeats), so the English arm reproduces the model's
  real behaviour rather than a harness fault.
- Extraction: BN 18/136 (13.2%), EN 29/136 (21.3%). Most extracted letters are
  incidental - a `1`/`A`/`D` that happens to sit in the runaway text - which is
  why accuracy is near zero: over extracted BN 22.22%, EN 24.14%.
- Paired: BN 2.94% [1.1, 7.3], EN 5.15% [2.5, 10.2], Δ **+2.21 pp**; flips:
  both right 2, BN-only right 2, EN-only right 5, both wrong 127. Majority
  baseline 39.0% - both arms are far below it, i.e. worse than answering `B`
  every time. The small positive Δ is noise on a handful of items, not evidence
  of an English advantage.
- This matches its canonical OCR-table row (figure crop F1 14.9, the lowest in
  the table). Read the row as "degenerate generation", not as a language gap.
- Result files: `results/ovisocr2_{bn,en,paired}.json`; server log
  `reports/logs/ovisocr2-server-canonical.log.err`, run log
  `reports/logs/ovisocr2-run.log`.
