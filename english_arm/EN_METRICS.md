# English-arm metrics (n = 136 per arm)

136 paired items per arm; temperature 0; max_tokens 256; thinking off. English question and option text is machine-translated and not human-verified. Figure text stays Bangla in both arms. Majority-class baseline is 39.0%.

## Table 1 — Split-MM MCQ

| Model | Backend | BN acc % [95% CI] | EN acc % [95% CI] | delta pp | BN extraction % | EN extraction % | Flips (both right / BN only / EN only / both wrong) |
|---|---|---|---|---|---|---|---|
| Gemini 3.1 Flash Lite | hosted, Google AI Studio direct | 96.32 [91.7, 98.4] | 89.71 [83.5, 93.8] | -6.62 | 97.1 | 91.9 | 121 / 10 / 1 / 4 |
| Qwen3-VL-8B | local llama.cpp, GGUF Q4_K_M | 83.82 [76.7, 89.1] | 81.62 [74.3, 87.2] | -2.21 | 93.4 | 91.9 | 102 / 12 / 9 / 13 |
| Nanonets-OCR2-3B | local llama.cpp, GGUF Q4_K_M | 32.35 [25.1, 40.6] | 76.47 [68.7, 82.8] | +44.12 | 44.1 | 97.1 | 41 / 3 / 63 / 29 |
| LFM3-VL-2B | local llama.cpp, GGUF Q4_K_M | 52.21 [43.9, 60.4] | 74.26 [66.3, 80.9] | +22.06 | 99.3 | 100.0 | 63 / 8 / 38 / 27 |
| Qwen3.5-4B | local llama.cpp, GGUF Q4_K_M | 62.50 [54.1, 70.2] | 68.38 [60.2, 75.6] | +5.88 | 67.6 | 71.3 | 69 / 16 / 24 / 27 |
| Gemma-4-E4B | local llama.cpp, GGUF Q4_K_M | 47.79 [39.6, 56.1] | 34.56 [27.1, 42.9] | -13.24 | 57.4 | 44.1 | 40 / 25 / 7 / 64 |
| OvisOCR2 | local llama.cpp, GGUF Q4_K_M | 2.94 [1.1, 7.3] | 5.15 [2.5, 10.2] | +2.21 | 13.2 | 21.3 | 2 / 2 / 5 / 127 |

## Table 2 — page OCR (n = 136, input formats_en/integrated_mm)

| System | Reference | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | figure-only | 72.4 | 33.4 | 867.3 | 13.8 | 503.3 | 16.8 | 4.3 | 4.2 |
| Tesseract `ben+eng` | figure-only | 25.1 | 12.6 | 861.7 | 43.7 | 500.7 | 4.5 | 0.0 | 0.0 |
| RapidOCR | figure-only | 16.6 | 10.6 | 804.8 | 50.9 | 388.7 | 4.3 | 0.4 | 0.4 |
| dots.ocr | figure-only | 20.0 | 9.7 | 858.1 | 51.8 | 467.1 | 4.5 | 0.9 | 1.6 |
| DeepSeek V4.1 Flash | full page | 91.8 | 91.7 | 9.3 | 4.3 | 13.9 | 86.5 | 86.9 | 91.1 |
| dots.ocr | full page | 74.7 | 80.4 | 29.0 | 19.4 | 33.0 | 63.8 | 59.6 | 67.2 |
| Tesseract `ben+eng` | full page | 71.2 | 72.6 | 31.8 | 17.1 | 45.3 | 56.7 | 41.2 | 61.7 |
| RapidOCR | full page | 54.4 | 61.9 | 31.0 | 21.3 | 52.5 | 52.1 | 28.4 | 64.3 |

## Notes

- Truncation floors: Gemma-4-E4B truncated 72 BN / 92 EN items at the 256-token cap; Qwen3.5-4B truncated 50 in each arm. EN accuracy for these models is a floor, not a ceiling.
- Nanonets-OCR2-3B extraction rate rose from 44.1% (BN) to 97.1% (EN); its BN accuracy (32.35%) sits below the 39.0% majority baseline.
- dots.ocr declines the Split-MM MCQ prompt in every modality; it is evaluated on page-input OCR only.
- OvisOCR2 is degenerate (HTML placeholder plus repeated tokens); both arms sit far below the majority baseline.
- DeepSeek V4.1 Flash is the strongest EN-page transcriber (full-page F1 91.7, WER 13.9, ANLS-C 91.1; question-token recall 99.4%).
- English question and option text is machine-translated, not human-verified; figure text stays Bangla in both arms.

## File inventory

- english_arm/results/*_paired.json (7 models)
- ocr/ocr_en_cli_scores.json
- ocr/dots_ocr_en_scores.json
- ocr/deepseek-v4.1-flash_en_page_scores.json
- english_arm/metrics_en.json
