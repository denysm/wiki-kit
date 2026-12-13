---
title: "Desk check: hexgrad/Kokoro-82M, MLX bf16 conversion at revision a71e4d3"
source: https://huggingface.co/hexgrad/Kokoro-82M
type: repos
authors: ["hexgrad"]
source_date: 2025-12-02
ingested: 2026-12-12
url: https://huggingface.co/hexgrad/Kokoro-82M
kind: model
version: "a71e4d3"
licence: Apache-2.0
tags: [catalog, desk-check, kind-model, text-to-speech, kokoro, mlx-audio, multilingual, french, local]
summary: "Kokoro-82M, an 82-million-parameter open text-to-speech model, read from its Hugging Face card, its voice table and the local snapshot of the MLX bf16 conversion (mlx-community/Kokoro-82M-bf16, revision a71e4d3), under Apache-2.0. It ships one French voice, ff_siwis, trained on under 11 hours; run through mlx-audio 0.6.10 with the language code f."
id: "repos:339aa7136ba4"
derived_by: "model"
sensitivity: internal
---

# Desk check: hexgrad/Kokoro-82M, MLX bf16 conversion at revision a71e4d3

Read on 2026-12-12 from the Hugging Face API and card of `hexgrad/Kokoro-82M` (main at `f3ff357`, licence field `apache-2.0`) and from the local snapshot of `mlx-community/Kokoro-82M-bf16` (revision `a71e4d38b236d968966a2002c4c895dbd12b1c3c`, licence field `apache-2.0`, last modified 2025-12-02). The model was run in a trial, see the trial record of 2026-12-12.

## Facts

- The snapshot holds `config.json`, `kokoro-v1_0.safetensors` (327115152 bytes) and a `voices` folder of `.safetensors` files, 522320 bytes for `ff_siwis`.
- Voice files by prefix: `a` and `b` English (American and British), `e` Spanish, `f` French, `h` Hindi, `i` Italian, `j` Japanese, `p` Portuguese, `z` Chinese; the second letter is `f` or `m` (female, male). French has one voice, `ff_siwis`.
- The model's VOICES.md: "Support for non-English languages may be absent or thin due to weak G2P and/or lack of training data. Some languages are only represented by a small handful or even just one voice (French)." French row: "Total French training data: <11 hours"; `ff_siwis`, female, target quality B, training data "<11 hours", overall grade B-, dataset SIWIS (University of Edinburgh DataShare).
- Grapheme-to-phoneme for French is espeak-ng, through `misaki` 0.9.4 with `espeakng-loader` and `phonemizer-fork`; `misaki[en]` pulls these in. mlx-audio 0.6.10 loads the model with `load_model` and `model.generate(text=..., voice=..., speed=..., lang_code=...)`; the language code is the first letter of the voice name.
- No network call is needed once the model is cached (`HF_HUB_OFFLINE=1` worked).

## Not checked

Training-data licences of each voice (the SIWIS corpus terms were not read); output rights of the generated speech.
