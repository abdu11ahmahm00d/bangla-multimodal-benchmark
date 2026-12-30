# T-012 Kaggle bundle

QLoRA fine-tune of Qwen2.5-VL-3B-Instruct on the Bangla MCQ task (T-012).
Train on the 1,351 non-pilot items (10% stratified validation carved out),
evaluate once on the held-out 200 pilot items. No local training, no secrets.

## Folder layout

- `build_dataset.py` — builds `bangla_mcq_t012/` (records.jsonl + flat images + metadata)
- `train_proposed.py` — training + evaluation script (Kaggle script kernel)
- `kernel-metadata.json` — Kaggle kernel metadata
- `bangla_mcq_t012/` — built dataset folder (created by build_dataset.py)
- `ds_upload/` — optional single-archive upload bundle (created by `--zip`)

Images are copied **flat into the dataset root** on purpose: this Kaggle CLI
(2.2.4) silently skips subfolders on `datasets create`.

Uploading 403 separate files is slow, because the CLI opens one HTTP request per
file and any DNS blip restarts the list — measured at several files per minute,
about 40 minutes total. `python kaggle/build_dataset.py --zip` therefore also
writes `ds_upload/bangla_mcq_t012.zip` (402 entries, 34.6 MB) next to a copy of
`dataset-metadata.json`; that bundle uploads as a single blob in about 25 s.
`train_proposed.py` accepts either layout: it uses `records.jsonl` in place when
present and otherwise extracts the archive once into `/kaggle/working/_data`.

## Prerequisites

- Kaggle CLI authenticated. This account uses an access token at
  `~/.kaggle/access_token`; `kaggle config view` should show `username: amaggle`.
- The username `amaggle` is already filled in `build_dataset.py` (`KAGGLE_ID`),
  `bangla_mcq_t012/dataset-metadata.json`, and `kernel-metadata.json`.

## Push commands

All Kaggle CLI work runs **inside WSL** (`Ubuntu-24.04`), per
`academic-stack/runbooks/kaggle-runbook.md` §1: the Windows CLI 403s on several
endpoints. Inside the distro, `export PATH="$HOME/.local/bin:$PATH"` first.

Build the dataset folder (add `--zip` for the single-archive bundle):

```
python kaggle/build_dataset.py --zip
```

Create the private dataset (`-r skip` keeps it private):

```
kaggle datasets create -p /mnt/c/Users/YourName/Documents/3rd_paper/kaggle/ds_upload -r skip
```

For later updates:

```
kaggle datasets version -p /mnt/c/Users/YourName/Documents/3rd_paper/kaggle/ds_upload -m "update"
```

Push the training kernel (starts the run; metadata already sets GPU):

```
kaggle kernels push -p /mnt/c/Users/YourName/Documents/3rd_paper/kaggle
```

Check status and fetch output (status is UPPERCASE):

```
kaggle kernels status amaggle/bangla-mcq-t012-qlora
kaggle kernels output amaggle/bangla-mcq-t012-qlora -p kaggle/output
```

## Runtime expectations

- T4 GPU (16 GB), internet enabled, private kernel.
- Expected wall clock: about 1-2 hours for 3 epochs.
- Kaggle limits: the session cap is about 9 hours and the weekly GPU quota is
  tracked by `kaggle quota` (30 h/week here). `train_proposed.py` enforces
  `TRAIN_MAX_SECONDS` (default 9000) so a slow run stops training, keeps the
  best adapter, and still evaluates the held-out 200 rather than being killed.
  Use `--resume` to continue from `/kaggle/working/checkpoint`.

## Smoke test

The script has a `--smoke` flag (2 train items, prints peak VRAM, no full run):

```
python train_proposed.py --smoke
```

A Kaggle script kernel cannot pass CLI args, so a smoke pass requires editing
the default or running the script elsewhere. For the real dispatch we run the
full kernel directly; it fails fast at step 0 if the environment is broken.

## Notes on metadata fields

- Booleans in `kernel-metadata.json` are **strings** (`"true"`/`"false"`).
  `enable_gpu: "true"` is what selects the T4; `machine_shape` is not needed.
- `dataset_sources` must match the dataset slug exactly (`amaggle/bangla-mcq-t012`).
- `title` must equal the last segment of `id`, and the JSON must be UTF-8 with
  **no BOM** — a BOM makes `kernels push` fail.
- `train_proposed.py` bootstraps missing packages (transformers>=4.49, peft,
  bitsandbytes, qwen-vl-utils, accelerate) on first run; internet must stay on.

## Outputs

Written to `/kaggle/working/`:

- `adapter_best/` — best LoRA adapter (by validation accuracy)
- `qwen25vl3b_mcran_lora.json` — per-pilot-item predictions
- `qwen25vl3b_mcran_lora_scores.json` — scores
- `metrics.json` — train/val sizes, accuracy, params, wall clock, peak VRAM
- `checkpoint/` — resumable checkpoint

After the 2026-12-31 run the local copies of `adapter_best/` and `checkpoint/`
(125 MB each) and the 33 MB built payloads (`bangla_mcq_t012/`, `ds_upload/`)
were deleted to free disk. Nothing is lost:

- Adapter: public on Hugging Face, re-download with
  `python -c "from huggingface_hub import snapshot_download as s; print(s('abdu11ahmahm00d/bangla-mcq-qlora-qwen2.5-vl-3b'))"`,
  or pull the run again with `kaggle kernels output amaggle/bangla-mcq-t012-qlora -p output`.
- Dataset payloads: `python build_dataset.py --zip` (or without `--zip`).
- Predictions, scores and `metrics.json` are kept locally, and copies are tracked
  in `eval/qwen25vl3b_mcran_lora*.json`.
