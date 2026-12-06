# english_arm — Split-MM English ablation (VMMU §4.4)

Runnable replication of VMMU's §4.4 English-translation ablation on the
136-item sample: Bangla Split-MM vs English Split-MM, same figure crops,
paired MCQ accuracy. **Read `PROTOCOL.md` first** — prompts, decoding,
scoring rules, and the translation caveat live there.

```powershell
py -X utf8 english_arm\build_data.py                       # (re)build + verify data
$env:VLM_MODEL='qwen3.5-4b-hauhaucs'; $env:VLM_PORT='8085'
py -X utf8 english_arm\run_split.py --arm both             # local llama.cpp
py -X utf8 english_arm\score.py --run qwen3.5-4b-hauhaucs  # paired BN vs EN
```

Layout: `data/manifest.jsonl` (136 rows, bn+en text, GT, image sha256) ·
`data/bn|en/<id>.txt` question blocks · `images/` crops (byte-identical to
`data/ocr136/`) · `prompts/` templates · `run_split.py` · `score.py` ·
`extract_answer.py` (vendored) · `results/` (created on first run).
