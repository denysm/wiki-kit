---
title: "Desk check: facebook/wav2vec2-xlsr-53-espeak-cv-ft revision 2c73378"
source: https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft
type: repos
authors: ["Facebook AI (Qiantong Xu, Alexei Baevski, Michael Auli)"]
source_date: 2021-12-10
ingested: 2026-12-12
url: https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft
kind: model
version: "2c73378"
licence: Apache-2.0
tags: [catalog, desk-check, kind-model, phone-recognition, ctc, wav2vec2, multilingual, pronunciation]
summary: "wav2vec2-xlsr-53-espeak-cv-ft read from its Hugging Face card and API metadata at revision 2c73378: a multilingual wav2vec2 phone recogniser fine-tuned on Common Voice that outputs a string of espeak-style phonetic labels, Apache-2.0, 16 kHz input, one 1263535127-byte PyTorch checkpoint."
sensitivity: internal
id: "repos:5202afe1b786"
derived_by: "model"
---

# Desk check: facebook/wav2vec2-xlsr-53-espeak-cv-ft revision 2c73378

## Repository facts

- Model page https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft, revision `2c733782da5604684829819a5eb744c193fe9398` (short `2c73378`). API: created 2022-03-02T23:29:05.000Z, `lastModified` 2021-12-10T17:18:39.000Z, not gated, 795294 downloads.
- Licence: card header `license: apache-2.0`.
- What it is (card): "This checkpoint leverages the pretrained checkpoint wav2vec2-large-xlsr-53 and is fine-tuned on CommonVoice to recognize phonetic labels in multiple languages." Language tag `multi-lingual`; paper "Simple and Effective Zero-shot Cross-lingual Phoneme Recognition" (arXiv 2109.11680).
- Input and output (card): "make sure that your speech input is sampled at 16kHz"; "the model outputs a string of phonetic labels. A dictionary mapping phonetic labels to words has to be used to map the phonetic output labels to output words."
- Usage (card): `Wav2Vec2Processor` and `Wav2Vec2ForCTC` from `transformers`, argmax over the logits, `processor.batch_decode`.
- Files (API, bytes): `pytorch_model.bin` 1263535127, `vocab.json` 4637, `config.json` 1856, `tokenizer_config.json` 412, `preprocessor_config.json` 212, `special_tokens_map.json` 85, `README.md` 3043. No safetensors file.

## How to run here

- **No clone.** Card: `https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft/raw/2c733782da5604684829819a5eb744c193fe9398/README.md`; metadata: `https://huggingface.co/api/models/facebook/wav2vec2-xlsr-53-espeak-cv-ft?blobs=true`.
- **Runtime**: PyTorch with `transformers`, in a virtual environment of its own.
- **Outbound calls**: the file download only.
- **Install steps to avoid**: torch and transformers in the kit's Python; a trial uses a throwaway environment after the user's yes.

## Parts (variants)

- `pytorch_model.bin`: 1263535127 bytes, the only checkpoint.
