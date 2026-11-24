# Build task: single-page OCR inspection UI

You are building **one page** of local web UI for this repository
(`C:\Users\YourName\Documents\3rd_paper`). A person drops in a single page image,
a local vision model transcribes it, and the page reports how the run went.
Nothing else. No auth, no database, no history, no batch mode in v1.

Read this brief fully before writing code. Then look at the repository files named
below so your code matches what already exists instead of guessing.

---

## 1. What exists (do not contradict these)

- The project is a Bangla multimodal benchmark. The OCR arm reads **one figure or
  page image at a time**. That is the exact shape of this UI's job.
- The OCR model is `qwen3.5-4b-hauhaucs`, served by `llama-server` over an
  OpenAI-compatible endpoint at `http://127.0.0.1:8085/v1/chat/completions`.
  Weights on this machine:
  - `D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf`
  - `D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf`
  - binary: `C:\Users\YourName\llama-cuda-new2\llama-server.exe`
- The request shape and prompt are already established in
  `ocr/run_model.py` and `ocr/vlm_ocr_local.py`. **Copy them; do not invent them.**
  The prompt string is exactly:
  `Transcribe all text visible in this image. Output only the transcribed text, nothing else.`
  Request: `temperature 0`, `max_tokens 2000`, `stream false`, one user message
  with `image_url` (data URL, base64) then `text`, plus
  `chat_template_kwargs: {enable_thinking: false}`. Timeout 400 s.
- Scoring already exists in `ocr/metrics.py` (`normalise`, `score_one`,
  `aggregate`, `classify_hypothesis`, `graphemes`, `words`). **Import it. Do not
  reimplement metrics.**
- The engine is **often not running**. Ports 8080 and 8081 are held by other
  services; 8083–8086 are normally free. Treat "engine offline" as a normal,
  well-designed state, not an error page.

## 2. Stack and constraints

- Python 3.11, Flask 3.1.3, Pillow, `regex`, `requests` are installed. Do not add
  dependencies, do not introduce Node, a bundler, a CSS framework, or a CDN.
  The page must work with no internet access.
- New files live under `webui/` only:
  `webui/app.py`, `webui/templates/index.html`, `webui/static/app.css`,
  `webui/static/app.js`, `webui/README.md`, `webui/fixtures/`.
- Run with `python webui/app.py`, bind **127.0.0.1:8090** only. No external
  listeners, no telemetry, no outbound calls other than the OCR endpoint.
- **Never modify** anything in `ocr/`, `dataset/`, `formats/`, `eval/`,
  `docs/methodology/`, `D:\llms\scripts\`, or any `.md` report. Read-only.
- Uploads go to `webui/uploads/` (gitignored), max **15 MB**, `png/jpg/jpeg/webp`
  only, and are deleted when the run finishes or after 1 hour, whichever is first.
  Never write an upload into `ocr/`, `dataset/`, or `papers/`.

## 3. The page

One route, `/`. One screen, two columns on desktop, stacked under 900 px.
Left column is input, right column is the report. No tabs, no wizard steps.

**Input column**
1. Drop zone: drag, click to browse, or paste from clipboard (Ctrl+V). Shows a
   thumbnail of what was chosen plus filename, dimensions and file size.
2. Optional reference box, collapsed by default: "Paste the correct text to score
   the run." Plain textarea, Bangla allowed. This is what unlocks the metrics.
3. Run button. Disabled with no image or while a run is in flight. During a run
   show elapsed seconds counting up — **never a fake percentage bar**.
4. A small engine line: `qwen3.5-4b-hauhaucs · :8085 · ready | offline`, refreshed
   on load and before each run.

**Report column** (empty state: one short line telling the person what will appear
here; nothing decorative)

1. **Verdict line** — one sentence built from the actual numbers, e.g.
   "1,204 characters in 6.3 s · 71% Bangla · output healthy". Never a canned
   praise sentence.
2. **Transcription** — the model's text, selectable, with copy and
   download `.txt`. Bangla must render properly (see §5).
3. **Run facts** — model, endpoint, image size, upload time, inference time,
   total time, characters, tokens, lines, HTTP status, and the output class from
   `classify_hypothesis` (`ok` / `empty` / `runaway`).
4. **Script composition** — a single horizontal bar, computed server-side, over
   grapheme clusters: Bangla, Latin, digits, other. Counts and shares in text
   beside it. This is the "is it even reading Bangla" signal.
5. **Scorecard** — only when a reference was supplied. Metrics from
   `metrics.score_one` + `aggregate`: token recall, F1, CER-seq, bagCER, WER,
   BLEU, ANLS-W, ANLS-C. Token recall is the set-overlap definition used in
   `ocr/run_model.py` (share of distinct reference words present in the
   hypothesis), not a new metric. When no reference is supplied, say plainly:
   "No reference supplied — CER, WER, BLEU and ANLS need one." and leave the
   numbers out. **Never estimate a metric from nothing.**
6. **Single-item checks** — pass/fail chips, each with its threshold shown:
   - G0 output non-empty
   - G1 Bangla floor: ≥ 10% of tokens contain Bangla code points (U+0980–U+09FF)
   - G3 degeneracy: `classify_hypothesis` returns `ok`
   Label them "single-item checks"; add one muted line that G4–G6 need repeated
   runs and multiple formats and are therefore not shown here.
7. **Raw** — a collapsible `<details>` with the JSON the server returned, and the
   exact request body sent (without base64).

States the page must handle, each with its own copy: engine offline, upload
rejected (type/size), request timeout, model returned empty output, model ran away,
non-UTF8 garbage. Every failure says what happened and what to do next.

## 4. Server contract

- `GET /` — the page.
- `GET /api/health` — `{engine: "up"|"down", url, model, latency_ms}` by probing
  `/health` on the OCR server with a 2 s timeout.
- `POST /api/ocr` — multipart: `image`, optional `reference`. Returns one JSON
  object: `{ok, error, engine:{...}, facts:{...}, text, script:{...}, checks:{...},
  score:{...}|null, timings:{...}, raw:{...}}`. The server does the model call,
  the script census, the checks and the scoring. The browser does no arithmetic.
- One run at a time. If a run is in flight, return 409 with a readable message.
  A second tab must not corrupt state.
- Server-side timeout 400 s; client shows elapsed time and a Cancel button that
  aborts the fetch and closes the socket.

## 5. Design

The audience is a researcher looking at a transcription, not a shopper. Aim for an
instrument panel: quiet surface, hairline rules instead of floating cards, one
accent, generous whitespace, numbers that line up.

- Canvas `#FAFAF8`, ink `#15171A`, secondary `#5B6067`, hairline `#E3E1DC`,
  accent `#B4532A`, success `#1F6F4A`, warning `#8A5A00`, error `#B3261E`.
- Type: `system-ui` for UI, a serif (`Georgia, "Iowan Old Style", serif`) for the
  page title and the verdict line only, `ui-monospace` with
  `font-variant-numeric: tabular-nums` for every number. Base 15–16 px, 1.55 line
  height, 8 px spacing scale.
- **Bangla text**: `font-family: "Nirmala UI", "Noto Sans Bengali", system-ui`.
  Line height **1.9**, no letter-spacing, no `text-transform`, no mono font.
  Bengali conjuncts must not break.
- Max content width 1120 px, 24 px gutters, 12 px radius maximum, motion 120 ms
  and `prefers-reduced-motion` respected.
- Keyboard: everything reachable, visible focus ring, `aria-live="polite"` on the
  status line, drop zone is a real `<label>`+`<input type="file">`.
- Contrast AA minimum. No emoji as UI icons, no gradient hero, no stock illustration.

## 6. Fixtures and honesty

- Put one real sample page in `webui/fixtures/` (use an existing render such as the
  Integrated-MM page images under `ocr/controlled/`, e.g. `D_BIO_*.png`) and one
  matching reference text so the scorecard can be demonstrated.
- A `MOCK_ENGINE=1` environment flag may return the fixture transcription for
  layout work. When it is on, the page must display a visible **SIMULATED** badge
  and the raw JSON must say `mock: true`. Default is off, and no other code path
  may fabricate a transcription, a metric, or a timing.
- If the engine is offline, the page says so and does not offer a run.

## 7. Acceptance tests (run these, report the result of each)

1. `python webui/app.py` starts on 127.0.0.1:8090 with no warnings that matter.
2. With the engine offline: page loads, engine line says offline, Run is disabled,
   no stack trace in the browser console.
3. Upload a fixture image with the engine up: transcription appears, timings are
   plausible, script bar sums to 100%.
4. Add the matching reference: scorecard appears, and `bagCER` for a perfect
   transcription is 0.0.
5. Upload a 20 MB file: rejected with a readable message, no server crash.
6. Upload a `.gif` or `.pdf`: rejected with a readable message.
7. Bangla in the transcription renders as conjuncts, not broken glyphs; check at
   360 px and 1440 px width.
8. Keyboard-only pass: reach the file input, run, copy, and the raw disclosure.
9. `grep` your new files for outbound URLs — only `127.0.0.1:8085` may appear.
10. Kill the engine mid-run: the page reports a timeout, not a frozen spinner.

## 8. Out of scope

Auth, databases, run history, multi-image batch, model comparison, streaming
tokens, PDF ingestion, deploying anywhere other than localhost, changing any
existing Python file, and any number that is not produced by a real run.

## 9. Done means

`webui/README.md` explains how to start the OCR server and the UI, lists the two
routes and the JSON contract, and records the acceptance results. The page looks
like one deliberate screen, not a form plus a dump. Nothing in the repository
outside `webui/` changed.
