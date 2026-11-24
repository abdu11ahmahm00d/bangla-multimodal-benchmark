# Handoff: phantom `llama-server` duplicates blocking a 136-figure OCR run

Paste everything below into a fresh session.

---

## The problem

Project: `C:\Users\YourName\Documents\3rd_paper`

A local OCR run over 136 figures has completed only **2**, across many hours and
several restarts. The cause is **not** the model and **not** the run script. It is
process management.

**Symptom 1 — duplicate `llama-server`.** `(Get-Process llama-server).Count` returns
`2`. Both are listed as listening on port 8085. One typically shows trivial CPU
(6.8s) while the other shows hundreds of seconds (315s, 441s). The runner POSTs to
`http://127.0.0.1:8085`, so it may land on the *idle* instance while the busy one
burns GPU on work nobody reads. Every stall in this project traced back to this,
never to model speed.

**Symptom 2 — unknown python processes.** `Get-CimInstance Win32_Process -Filter
"Name='python.exe'"` returns ~17 processes. None are the run script
(`ocr/vlm_ocr_local.py`). Two of them run `main.py`. Their identity and owner are
unknown; the user has confirmed they are probably from other unrelated sessions.

**Symptom 3 — runners die silently.** Launches via `Start-Process` + `.bat`, and via
detached `cmd.exe`, do not survive. No traceback. Empty stderr. The checkpoint file
`ocr/qwen3vl-4b-thinking_ocr.json` never advances.

**Symptom 4 — two servers appear again within minutes** of killing all of them and
starting exactly one. Something is respawning them.

## What to investigate, in this order

1. **Identify every process holding port 8085**, and every `llama-server.exe`.
   ```powershell
   Get-NetTCPConnection -State Listen -LocalPort 8085 |
     ForEach-Object {
       $p = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
       [PSCustomObject]@{ Port=$_.LocalPort; Pid=$_.OwningProcess; Name=$p.ProcessName;
                          CPU=[math]::Round($p.CPU,1); Start=$p.StartTime }
     } | Format-Table -AutoSize
   ```
   If `OwningProcess` disagrees with the pids `Get-Process llama-server` reports,
   that discrepancy **is** the bug — you are talking to a different server than
   you think.

2. **Establish parentage and respawn behaviour.** For each `llama-server.exe` and
   each `main.py`:
   ```powershell
   Get-CimInstance Win32_Process -Filter "Name='llama-server.exe' or Name='python.exe'" |
     Select-Object ProcessId, ParentProcessId, CreationDate, CommandLine | Format-List
   ```
   A parent that is not my shell is the thing re-creating these.

3. **Confirm nothing of mine is running**, then start exactly one server and verify
   it stays at one:
   ```powershell
   Get-Process python,llama-server -ErrorAction SilentlyContinue |
     Where-Object { $_.Path -like '*3rd_paper*' -or $_.ProcessName -eq 'llama-server' } |
     Stop-Process -Force
   Start-Sleep -Seconds 6
   (Get-Process llama-server -ErrorAction SilentlyContinue | Measure-Object).Count   # must be 0
   ```

4. **Consider whether those 17 pythons are the real cause.** They may be competing
   for GPU or memory. `nvidia-smi` will show whether VRAM is already consumed by
   something else before my model even loads.

## Ground truth about the workload

The run is **cheap**. The two figures that completed took **7.0s and 23.3s**. So 136
figures is roughly **30 minutes of pure compute**. A run this fast that stalls for
hours is an infrastructure fault by definition — do not investigate the model,
the prompt, or the metrics.

## Model and flags currently in use

```
weights  D:\llms\vision\qwen3vl-4b-thinking\qwen3vl-4b-thinking-Q4_K_M.gguf   (2497 MB, byte-verified)
mmproj   D:\llms\vision\qwen3vl-4b-thinking\mmproj-qwen3vl-4b-thinking-Q8_0.gguf (454 MB)
binary   C:\Users\YourName\llama-cuda-new\llama-server.exe
port     8085
flags    -ngl 99 -fa on -c 16384 -n 8192 -np 1 --temp 0 --jinja
env      OCR_BUDGET=7200  OCR_MAXTOK=8000  PYTHONIOENCODING=utf-8
```

## The scripts (already written, do not rewrite)

- `ocr/vlm_ocr_local.py` — reads `ocr/ocr_subset.json`, transcribes each figure,
  writes `ocr/qwen3vl-4b-thinking_ocr.json`. **Resumable**, checkpoints every 2
  figures, already-performed figures are skipped.
- `ocr/score_vlm_ocr.py` — scores a run file into F1 / CER / bagCER / WER / BLEU.

Invoked as:
```
python -X utf8 -u ocr\vlm_ocr_local.py
python -X utf8 -u ocr\score_vlm_ocr.py
```

## Two known traps in the harness

1. **Never pipe the runner through `Select-Object -Last N`.** It buffers the whole
   stream and prints nothing until exit, so a 40-minute run looks identical to a
   hang. This caused at least three wasted aborts.
2. **Empty output is not persisted as failure.** A figure that returns `hyp: ''`
   gets written to the checkpoint and is then skipped forever. Those must be
   deleted from the run file by hand so they retry.

## Success criterion

`ocr/qwen3vl-4b-thinking_ocr.json` reaches **136** entries, at roughly 7–25s per
figure, with `llama-server` count staying at exactly 1 for the duration.