# 12 — Nanonets-OCR2-3B: markup output, and a reproducibility failure

**The first model whose output is not a transcription.** It emits document markup
(`<table><tr><td>`, `<img>` description blocks, `<mermaid>` diagram source) instead of bare
text, and its Bangla underneath is orthographically corrupted. Two separate findings, plus one
methodological problem I had to fix before any of it could be scored.

---

## Setup

| | |
|---|---|
| weights | `D:\llms\vision\nanonets-ocr2-3b\Nanonets-OCR2-3B.Q4_K_M.gguf` — 1,929,901,888 B |
| projector | `Nanonets-OCR2-3B.mmproj-Q8_0.gguf` — 847,768,704 B |
| total | 2.78 GB |
| repo | `mradermacher/Nanonets-OCR2-3B-GGUF` |
| launch | `llama-server.exe -m <weights> --mmproj <proj> -ngl 99 --host 127.0.0.1 --port 8085 -c 4096 --jinja --flash-attn on` |
| VRAM at load | 4,714 MiB used / 3,346 MiB free (with eg2 resident on 8081) |
| harness | `ocr/vlm_ocr_local.py`, `VLM_MODEL=nanonets-ocr2-3b`, `OCR_BASIS=all`, `OCR_MAXTOK=2000` |

### Download note

The `hf` CLI used the **xet** backend and transferred at ~43 KB/s — projected 14 hours.
Plain `curl` against the classic CDN path (`huggingface.co/<repo>/resolve/main/<file>`) pulled
both files in **281 s** total, ~10 MB/s. Both files are byte-exact against the HF API sizes.
**For large model files on this machine, use curl, not the `hf` CLI.**

---

## Finding 1 — it emits markup, not text

Representative output:

```
<table>
  <tr>
    <td>
      <img>Illustration of a human body showing the respiratory system. The ...
      </td>
    <td>শ্বাস গ্রহণ বা প্রশ্বাস</td>
  </tr>
</table>
```

43 of 136 hypotheses (32%) contain markup. The `<img>` blocks are *descriptions of figures*,
not transcriptions of lettering; `<mermaid>` blocks are diagram source code. Scoring the raw
output against a human-verified reference therefore measures **output format** as much as
**reading ability** — raw CER-seq is 337, because the hypothesis is 3.4× longer than the
reference.

## Finding 2 — the Bangla is orthographically corrupted

Even after removing markup, the orthography is wrong in a way that matters for a *spelling*
benchmark: `শ্বাস গ্রহণ` → `শুশুস গ্রহণ`, `ফুসফুস` → `ফুসসুস`, `মধ্যচ্ছদা` → `মধ্যাধা`. This is a
model-level failure, not a rendering one.

---

## The methodological problem I had to fix first

**The first 136-figure run was not reproducible.** I launched the server, ran the model over
all 136 figures, and scored the result. When I later re-ran three of those figures against a
freshly launched server, the output did **not** match what was stored:

| figure | stored | fresh |
|---|---|---|
| `BIO_0554c672` | 129 chars, plain text | 732 chars, markup |
| `CHEM_0305595f` | 51 chars | 1 char |
| `BGS_a7fe4f76` | 5 chars | 5 chars |

Same model, same request body, `temperature 0`, `enable_thinking: false`. The difference is
the **server configuration the run was produced under**, which was never recorded. A
benchmark that claims temperature-0 determinism cannot ship a run it cannot reproduce, so
the old file was archived to `ocr/_archived_nanonets-ocr2-3b_ocr_OLDCONFIG.json` and all
136 figures were re-run fresh under the configuration recorded above.

**Lesson: record the server launch flags with the run, not in a separate document.** The
flags are part of the result.

## The fix — markup extraction with a provable no-op

`ocr/textnorm.py` extracts plain text from document markup:

- drops `<img>…</img>` and `<mermaid>…</mermaid>` blocks wholesale — they *describe* figures,
  they do not transcribe lettering
- turns `</td>`, `</tr>`, `<br>` into line breaks so table rows survive
- strips remaining tags and unescapes entities

**Fairness guarantee:** `strip_markup` returns the input string byte-for-byte unchanged when
no tags are present. Verified per run — the scorer prints how many hypotheses contained
markup and how many were actually altered:

```
qwen3vl-8b           norm=strip   0/134 hypotheses contained markup, 0 altered
qwen3.5-4b-hauhaucs  norm=strip   1/136 hypotheses contained markup, 1 altered
```

So the normalisation cannot be quietly favouring Nanonets: for every other model it changes
nothing, and the comparison before/after is legitimate rather than a model-specific favour.
`OCR_NORM=raw` scores the output exactly as emitted, for the transparent comparison.

## Finding 3 — the server's `-c` changes the OUTPUT, so it is part of the protocol

I assumed `-c` was only a capacity setting: it decides whether a request fits, and greedy
decoding should not care how much KV space was reserved. **That was wrong.** Re-running
figures from the archived `-c 4096` run against a server at `-c 16384` changed the output:

| figure | ctx 4096 | ctx 16384 |
|---|---|---|
| `BGS_350b6fd1` | `國民革命功臣纪念碑` (9 chars) | `國` (1 char) |
| `BGS_de095fb7` | 74 chars | 80 chars, different wording |
| `BIO_0554c672` | 988 chars | 732 chars |
| `BGS_a7fe4f76` | 5 chars | 5 chars (identical) |

The mechanism: a smaller `n_ctx` leaves less room for image tokens, so the vision
encoder emits a differently-sized prompt, and greedy decoding over a different prompt
gives a different continuation. **`-c` is a decoding parameter wearing a capacity
parameter's clothes.**

Consequences:

- The archived ctx-4096 run (128/136 complete) was **not** mergeable with a ctx-16384
  run. It was discarded and all 136 figures re-run at a single context.
- **Never mix contexts within one table.** It corrupts rows silently — no error, no
  crash, just a different answer, which then looks like a model difference.
- The 8 figures that failed with `Context size has been exceeded` at ctx 4096 are not
  "hard figures". They are figures whose markup output needs more room than 4096
  provides, and the server refused them outright.

Final configuration for this model's row: **`-c 16384`, `--flash-attn on`, `--jinja`,
`-ngl 99`, `OCR_MAXTOK=2000`.**

## The one environmental thing that actually works

Backgrounded harness processes were **reaped mid-request** — silently, with an empty
stderr and the server logging `cancel task`. `Start-Process` and a WMI
(`Win32_Process.Create`) spawn both died. The reliable pattern:

- run **four foreground workers**, sharded over disjoint halves of the todo list
  (`VLM_SHARD=k/4`), each writing its own output file, merged afterwards by
  `ocr/rebalance_shards.py`
- the server has 4 slots, so 4 workers overlap and the run goes **5.5x faster** than
  one worker (11 figures in 265 s versus 2 in 230 s)

`VLM_SHARD` and `ocr/rebalance_shards.py` are additions to the harness made for this run
and are reusable for any slow model.

- `curl` instead of the `hf` CLI for large files.
- Checking reproducibility against a *fresh* server rather than trusting a stored run.
- Scoring with and without normalisation and publishing both.

## What went wrong

- The original run was produced under an unrecorded configuration and was silently
  unreproducible. The mistake was not the run; it was not verifying it, and not recording
  the flags alongside the artefact.
- A late claim that the stored run was "clean plain text" was based on sampling two
  convenient figures; 43 of 136 did contain markup. Counting, not eyeballing.

## Reproduce

```powershell
& 'C:\Users\YourName\llama-cuda-new2\llama-server.exe' `
  -m 'D:\llms\vision\nanonets-ocr2-3b\Nanonets-OCR2-3B.Q4_K_M.gguf' `
  --mmproj 'D:\llms\vision\nanonets-ocr2-3b\Nanonets-OCR2-3B.mmproj-Q8_0.gguf' `
  -ngl 99 --host 127.0.0.1 --port 8085 -c 4096 --jinja --flash-attn on

$env:VLM_MODEL='nanonets-ocr2-3b'; $env:VLM_OUT='nanonets-ocr2-3b'
$env:VLM_THINKING='off'; $env:VLM_PORT='8085'
$env:OCR_BASIS='all'; $env:OCR_MAXTOK='2000'
python ocr\vlm_ocr_local.py

$env:OCR_NORM='strip'; python ocr\score_vlm_ocr.py   # primary
$env:OCR_NORM='raw';   python ocr\score_vlm_ocr.py   # transparent comparison
```
