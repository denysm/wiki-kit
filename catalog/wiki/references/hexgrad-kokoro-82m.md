---
title: "hexgrad/Kokoro-82M"
category: reference
kind: model
areas: [learning-languages, live-speech-and-calls]
url: https://huggingface.co/hexgrad/Kokoro-82M
version: "a71e4d3"
licence: Apache-2.0
desk_checked: 2026-12-12
sources:
  - raw/notes/trials/2026-12-12-french-tts-voices-for-a-speaking-tutor.md
  - raw/repos/hexgrad-kokoro-82m-desk-check-2026-12-12.md
created: 2026-12-12
updated: 2026-12-12
tags: [catalog, card, area-learning-languages, area-live-speech-and-calls, kind-model, text-to-speech, kokoro, mlx-audio, french, local]
confidence: medium
volatility: warm
verified: 2026-12-12
summary: "Kokoro-82M, an 82-million-parameter open text-to-speech model under Apache-2.0, run as an MLX bf16 conversion through mlx-audio on Apple Silicon. Its one French voice, ff_siwis, spoke 8 tutor sentences with 2.2% WER (a digit-format miss only), real-time factor 0.055 warm, 327 MB. Tried for French; nobody has listened to it yet."
id: "wiki:7af8a486399a"
derived_by: "model"
cites: ["notes:fea1061a4eb3", "repos:339aa7136ba4"]
sensitivity: internal
---

# hexgrad/Kokoro-82M

> A Hugging Face model (kind `model`, licence Apache-2.0, MLX bf16 conversion at revision `a71e4d3` read): a small neural text-to-speech model with many voices, used here through the `mlx-audio` Python package on Apple Silicon. Its one French voice `ff_siwis` was tried for a speaking tutor's voice.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Speak French text locally, free, as a language tutor's voice | `ff_siwis` | learning-languages |
| Speak text in a second language from a script and write it to a file | `ff_siwis` | live-speech-and-calls |
| Speak English text locally with a choice of voices | English voices | live-speech-and-calls |

## Run it here

- **Clone or files**: none; the weights are a Hugging Face snapshot of `mlx-community/Kokoro-82M-bf16` (`kokoro-v1_0.safetensors`, 327115152 bytes, plus a `voices` folder). Read first: the desk check and the trial record.
- **Version**: `a71e4d3` is the revision of the MLX conversion; the original repository's main read `f3ff357`.
- **How it ran**: a throwaway `uv` virtual environment with `mlx-audio==0.6.10`, `misaki[en]`, `espeakng-loader`, `phonemizer-fork`, `spacy`, `num2words` and `soundfile`; `load_model`, then `model.generate(text=..., voice="ff_siwis", lang_code="f")`. Long texts: split by sentence or newline.
- **Switch off**: with the model already cached, `HF_HUB_OFFLINE=1` keeps it offline.
- **Do not install**: nothing system-wide; the environment is per project, and real use waits for the user's yes after someone has listened to the voice.

## What's inside

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| `ff_siwis` (French) | The only French voice, trained on under 11 hours (grade B-); 2.2% WER on 8 sentences, warm real-time factor 0.055, 0.17 to 0.26 s per sentence, first sentence 2.3 s. | tried | A venv of about 1.2 GB, the 327 MB model, Apple Silicon | The real task: a person listens to the voice in a French lesson and judges accent and rhythm. |
| English voices (`af_*`, `am_*`, `bf_*`, `bm_*`) | American and British voices of the same model. | listed | The same venv and model | Read when an English voice is needed. |
| Other voices (Spanish, Hindi, Italian, Japanese, Portuguese, Chinese) | Voices of other languages, by file name. | listed | The same venv and model | Read when one of those languages is needed. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-12 | Speak 8 French tutor sentences to files, score by Whisper | `ff_siwis` | 2.2% WER (2 of 90 words, a digit-format miss), real-time factor 0.055, load 1.5 s. | No cost; a 1.2 GB environment | [trial record](../../raw/notes/trials/2026-12-12-french-tts-voices-for-a-speaking-tutor.md) |

## Verdict

The fastest French route tried inside one warm process that was timed in-process (Supertonic-3 timings include process start), with a permissive licence. Intelligibility by Whisper is the same as every other engine tried, so only listening can decide whether its single, thinly trained French voice is good enough for a tutor. Revisit after someone listens, or when the model gets a second French voice.

## See Also

- [[area-learning-languages|Learning languages]] ([Learning languages](../topics/area-learning-languages.md)): area page
- [[area-live-speech-and-calls|Live speech and calls]] ([Live speech and calls](../topics/area-live-speech-and-calls.md)): area page
- [[nvidia-nemo-speech-cpp|NVIDIA/NeMo-Speech.cpp]] (../references/nvidia-nemo-speech-cpp.md): `synthesize`, tried against it for French
- [[fluidinference-fluidaudio|FluidInference/FluidAudio]] (../references/fluidinference-fluidaudio.md): Supertonic-3, tried against it for French
- [[apple-speech-synthesis|Apple speech synthesis (say, AVSpeechSynthesizer)]] (../references/apple-speech-synthesis.md): the baseline French voices

## Sources

- [Desk check: hexgrad/Kokoro-82M, MLX bf16 at a71e4d3](../../raw/repos/hexgrad-kokoro-82m-desk-check-2026-12-12.md): files, voice table, licence, how it loads.
- [Trial: four local French voices for a second-language speaking tutor](../../raw/notes/trials/2026-12-12-french-tts-voices-for-a-speaking-tutor.md): WER, speed, sizes.
