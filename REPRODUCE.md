# Run the 136-figure OCR benchmark from a clone

This repository carries everything needed to **run and score** the 136-figure OCR
benchmark on a new model, except the model weights and the inference server binary.
The 136 source figures are bundled in `data/ocr136/` (11.4 MB) with SHA-256 hashes,
so no external corpus is required for the figure-input condition.

The textbook figures remain the property of the Bangladesh National Curriculum and
Textbook Board. The bundle is for reproducing this study; do not redistribute it.

## 1. Verify the clone

```powershell
python -X utf8 scripts\verify_ocr136.py
```

Expected: `OK: 136 images, 136 page references, 136 hashes verified`.

The check confirms 136 referenced rows, 136 full-page references, all bundled image
hashes, and that every row resolves to a real image. `ocr/paths.py` prefers the original
absolute path recorded in `ocr/ocr_subset.json` when it exists and falls back to the
bundle, so the same scripts work on the author's machine and on a clone anywhere else.

## 2. Install

Python 3.11 and:

```powershell
pip install regex sacrebleu
```

No other packages are needed for the VLM OCR path. The classical-engine and
page-rendering paths need Tesseract with `ben.traineddata`, Playwright/Chromium,
Pillow and the Noto fonts; those are optional for the figure-input benchmark.

## 3. Start an inference server

Any OpenAI-compatible local server that accepts an image in a chat message works.
The published baseline used `llama-server` with the 4B vision model:

```powershell
$llama = 'C:\Users\YourName\llama-cuda-new2\llama-server.exe'
$model = 'D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf'
$mmproj = 'D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf'
& $llama -m $model --mmproj $mmproj --port 8085 -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 256 -np 1 --jinja --temp 0
```

Check with `curl http://127.0.0.1:8085/health`. Keep `-c 8192` or larger: context size
changes the output, so it is part of the run condition, not a capacity knob. A vendor
API can be substituted by changing `VLM_PORT` and the model name only if the endpoint
accepts the same request body.

## 4. Run the benchmark on a new model

```powershell
$env:VLM_MODEL = 'your-model-id'
$env:VLM_OUT   = 'your-model-id'
$env:VLM_PORT  = '8085'
$env:OCR_BASIS = 'all'       # 136; 'clean' (126) is robustness only
$env:OCR_REF   = 'figure'    # match OCR_INPUT='figure'
python -X utf8 ocr\vlm_ocr_local.py
```

This runs the identical 136 images with the identical prompt, writes per-item
hypotheses to `ocr/<model>_ocr.json`, and records a run card in
`ocr/<model>_runmeta.json`. It resumes after interruption and never persists a failed
request. For the page-input condition set `OCR_INPUT=page` and `OCR_REF=page` together;
that requires regenerating `formats/integrated_mm/<id>.png` first, which needs the
Noto fonts and Chromium.

## 5. Score

```powershell
$env:VLM_OUT = 'your-model-id'
$env:OCR_REF = 'figure'
python -X utf8 ocr\score_vlm_ocr.py
python -X utf8 ocr\full_table.py
```

`score_vlm_ocr.py` normalises Unicode and computes the eight metrics on grapheme
clusters. `full_table.py` rebuilds both reference tables and the per-region diagnostic.
Every number is recomputed from stored hypotheses; nothing in the tables is typed by
hand.

## Fixed conditions — do not change between systems

- prompt: `Transcribe all text visible in this image. Output only the transcribed text, nothing else.`
- `OCR_BASIS=all` (136) is the primary basis; 126 is robustness only.
- figure-input results are scored against the figure reference; page-input results
  against the page reference. Mixing them penalises a system for text it never saw.
- sampling seed `20261005`; bootstrap seed `11`.

Serving details, gate definitions and the authoritative baseline are in `BASELINE.md`.
The experimental design and its justification are in `docs/methodology/METHODOLOGY.pdf`.
