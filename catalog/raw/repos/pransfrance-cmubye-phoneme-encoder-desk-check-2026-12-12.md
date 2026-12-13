---
title: "Desk check: Pransfrance/cmubye-phoneme-encoder revision 454fa24"
source: https://huggingface.co/Pransfrance/cmubye-phoneme-encoder
type: repos
authors: ["Pransfrance"]
source_date: 2026-08-04
ingested: 2026-12-12
url: https://huggingface.co/Pransfrance/cmubye-phoneme-encoder
kind: model
version: "454fa24"
licence: Apache-2.0
tags: [catalog, desk-check, kind-model, phone-recognition, ctc, wav2vec2, pronunciation-assessment, speechocean762]
summary: "cmubye-phoneme-encoder read from its Hugging Face card and API metadata at revision 454fa24: a wav2vec2-XLS-R-300M phone-CTC encoder fine-tuned on speechocean762 for pronunciation assessment, 42-token IPA vocabulary, Apache-2.0, one 1261987832-byte safetensors checkpoint; scoring lives in a separate project."
sensitivity: internal
id: "repos:729d7e584c31"
derived_by: "model"
---

# Desk check: Pransfrance/cmubye-phoneme-encoder revision 454fa24

## Repository facts

- Model page https://huggingface.co/Pransfrance/cmubye-phoneme-encoder, revision `454fa24e22a19c86bba9e91c2b154ee34779d849` (short `454fa24`). API: created 2026-08-04T09:51:53.000Z, `lastModified` 2026-08-04T09:53:58.000Z, not gated, 79 downloads.
- Licence: card header `license: apache-2.0`; language `en`.
- What it is (card): "wav2vec2-XLS-R-300M phone-CTC encoder, fine-tuned on speechocean762 for pronunciation assessment. Drop-in for `vitouphy/wav2vec2-xls-r-300m-timit-phoneme`; same 42-token IPA vocabulary."
- Results on the held-out speechocean762 test split (card): PER 0.1755 against 0.4043 for the base; phone-level PCC vs human scores 0.705 against 0.568; word-level PCC 0.665; utterance PCC 0.712; mispronunciation detection AP 0.652.
- Training (card): targets are "what the annotators heard, not what the prompt said"; 10 epochs, all 24 transformer layers unfrozen.
- Scope (card): "The encoder alone gives frame-level phone posteriors. Alignment, GOP, error decoding, completeness and the calibrated scoring head live in CMUBYE" (a separate GitHub project, not read).
- Limitation (card): "Fine-tuned on Mandarin-L1 English learners, ~46% of them children aged 6-8"; "not adapted to any specific target population".
- Files (API, bytes): `model.safetensors` 1261987832, `vocab.json` 489, `config.json` 2034, `tokenizer_config.json` 2941, `added_tokens.json` 239, `processor_config.json` 299, `README.md` 2014.

## How to run here

- **No clone.** Card: `https://huggingface.co/Pransfrance/cmubye-phoneme-encoder/raw/454fa24e22a19c86bba9e91c2b154ee34779d849/README.md`; metadata: `https://huggingface.co/api/models/Pransfrance/cmubye-phoneme-encoder?blobs=true`.
- **Runtime**: PyTorch with `transformers` (`AutoModelForCTC`, `AutoProcessor`), in a virtual environment of its own.
- **Outbound calls**: the file download only.
- **Install steps to avoid**: torch and transformers in the kit's Python; a trial uses a throwaway environment after the user's yes.

## Parts (variants)

- `model.safetensors`: 1261987832 bytes, the only checkpoint.
