# Book page reader

A single local page for one job: drop in a photo of a Bangla book page, let
`qwen3.5-4b-hauhaucs` read it, and show which printed page it is, whether the
reading looks sound, and the text itself. No auth, no database, no history, no
batch mode.

The page is served by Flask on `127.0.0.1:8090` and talks to a local
`llama-server` on `127.0.0.1:8085`. Nothing leaves the machine.

This is the reader view only. Scores, script shares, single-item codes and raw
request/response JSON are not part of the interface.

---

## Start the OCR engine

The weights and binary are already on this machine:

- model: `D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf`
- projector: `D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf`
- binary: `C:\Users\YourName\llama-cuda-new2\llama-server.exe`

From PowerShell:

```powershell
& 'C:\Users\YourName\llama-cuda-new2\llama-server.exe' `
  -m 'D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf' `
  --mmproj 'D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf' `
  -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 256 -np 1 `
  --jinja --temp 0 --host 127.0.0.1 --port 8085
```

`GET http://127.0.0.1:8085/health` should return `{"status":"ok"}`. The page
also treats an offline engine as a normal state: it says `Reader offline`,
disables Run, and checks again before every run.

## Start the UI

```powershell
python webui/app.py
```

Open `http://127.0.0.1:8090`.

If another local process owns port 8090, use the test override (the default is
still 8090):

```powershell
$env:WEBUI_PORT='18090'
python webui/app.py
```

For layout work without a model, the explicit mock mode returns the fixture
transcription:

```powershell
$env:MOCK_ENGINE='1'
python webui/app.py
```

Mock mode is off by default. While on, the page shows a visible **SIMULATED**
badge. No other code path fabricates a transcription.

---

## Page identity

Every benchmark sample id names the printed page it was cropped from. The index
is built from `formats/manifest.json` and committed as `webui/page_index.json`:

```powershell
python webui/build_page_index.py
```

Shape: `id -> {subject, chapter, page, source}`, where `page` comes from the
collector's source filename (`Chem_pg_149.png`, `Bio_Page_53_...`,
`physics_page_14.png`, `BGS_Page_04.jpg`) and `chapter` is normalised to
`Chapter N`, or `null` for sheet pages such as `Questions`.

An upload is matched by the sample id in its filename
(`SUBJ_<8 hex>`, for example `D_CHEM_86e0e8cb.png`). The page number is never
guessed from the pixels. A renamed or arbitrary photo shows **Page not
indexed** with a plain explanation.

Current index: 1,551 records over 310 subject+page pairs; every record resolved
a page.

## Routes and contract

### `GET /`

The page. One screen, two columns above 990 px, stacked below. The input panel
sits on the left; the reading sits on the right. The page follows the OS colour
scheme with a manual light/dark toggle remembered in `localStorage`;
`Ctrl/Cmd+Enter` runs, `Esc` cancels. Nothing is fetched from outside this host.

### `GET /api/health`

Probes `GET /health` on the OCR server with a 2 s timeout.

```json
{
  "engine": "up",
  "url": "http://127.0.0.1:8085/v1/chat/completions",
  "model": "qwen3.5-4b-hauhaucs",
  "latency_ms": 4.0,
  "mock": false
}
```

`engine` is `up` or `down`.

### `POST /api/ocr`

`multipart/form-data` with one field:

- `image` — required; PNG, JPEG or WebP; at most 15 MB.

One run at a time. A second concurrent request gets `409` with a readable
message. The model call has a 400 s server-side timeout.

Success response:

```json
{
  "ok": true,
  "error": null,
  "engine": {"engine": "up", "url": "...", "model": "...", "latency_ms": 4.0, "mock": false},
  "page": {
    "indexed": true,
    "subject": "Chemistry",
    "chapter": "Chapter 7",
    "page": 149,
    "source": "Chem_pg_149.png"
  },
  "status": {
    "label": "Text recognised",
    "tone": "ok",
    "note": "The page was read and the text is ready below."
  },
  "text": "...",
  "mock": false
}
```

`page` is `{"indexed": false}` when the filename carries no known sample id.
`status` is one plain verdict:

- `Text recognised` — all internal checks agree the reading is usable.
- `Needs a look` — empty output, runaway repetition, or almost no Bangla; the
  note says what to try next.

Error response shape:

```json
{
  "ok": false,
  "error": {"code": "engine_offline", "message": "...", "hint": "..."},
  "engine": {"engine": "down"},
  "page": null,
  "status": null,
  "text": "",
  "mock": false
}
```

Error codes: `engine_offline` (503), `upload_rejected` (400/413), `busy` (409),
`timeout` (504), `engine_lost` (502), `upstream_error` (502), `bad_response`
(502). Every message says what happened and what to do next.

### What stays on the server

The model call, the page lookup and the status decision happen in
`webui/app.py`. The browser only formats and displays what came back.

- `classify_hypothesis` and `words` come from `ocr/metrics.py`. Nothing in
  `ocr/` was changed.
- The Bangla floor only decides the wording of `status`; it is not displayed as
  a number or a score.

---

## Fixtures

- `fixtures/D_CHEM_86e0e8cb.png` — copied from
  `ocr/controlled/D_CHEM_86e0e8cb.png` (Integrated-MM page image). It resolves
  to Chemistry · Chapter 7 · Page 149.
- `fixtures/reference.txt` — the matching reference text from
  `ocr/ocr_page_reference.json` key `CHEM_86e0e8cb`. Kept for benchmark work;
  the reader UI no longer reads it.
- `fixtures/mock_transcription.txt` — the fixture transcription used only by
  `MOCK_ENGINE=1`.

The source files under `ocr/` are untouched.

---

## Acceptance results (14 Nov 2026)

Test machine: Windows, Python 3.11.9, Flask 3.1.3, Pillow 12.3.0. Mock engine
for the UI pass; engine health was checked separately. The UI ran on
`127.0.0.1:18090`.

| # | Check | Result |
|---|-------|--------|
| 1 | Fixture with mock engine | **PASS.** Page card `Page 149`, meta `Chemistry · Chapter 7 · Chem_pg_149.png`; status `Text recognised`; 1,017 characters shown; file preview visible. |
| 2 | Renamed photo | **PASS.** Page card `Page not indexed` with a plain explanation; transcription still shown. |
| 3 | Non-image bytes with a `.png` name | **PASS.** `Photo not accepted`, `The file could not be read as an image.`, re-export hint. |
| 4 | No research UI remains | **PASS.** No scorecard, checks, script bar, run facts, raw JSON or reference field in the DOM. |
| 5 | Copy / download | **PASS.** Copy writes the transcription and flashes `Copied`; Download saves `<photo name>.txt`. |
| 6 | Engine offline at load | **PASS.** `Reader offline`, Run disabled, status line names the port. |
| 7 | Upload and cancel paths | **PASS.** Size/type rejections, cancel, and `409 busy` messages are unchanged and plain. |

The real-engine take (16–32 s per page, Bangla conjuncts at 360 px and 1440 px)
was verified in the previous acceptance pass; this rewrite changed presentation,
not the model path.

---

## Files

```text
webui/
  app.py
  build_page_index.py
  page_index.json
  templates/index.html
  static/app.css
  static/app.js
  fixtures/
    D_CHEM_86e0e8cb.png
    reference.txt
    mock_transcription.txt
  showcase/
  README.md
  .gitignore        # uploads/, __pycache__/, *.pyc
```

Nothing outside `webui/` was modified.
