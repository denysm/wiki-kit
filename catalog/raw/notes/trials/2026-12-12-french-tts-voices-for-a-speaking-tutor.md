---
title: "Trial: four local French text-to-speech voices for a second-language speaking tutor"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-12
ingested: 2026-12-12
repo: hexgrad/Kokoro-82M
part: "Kokoro-82M bf16 voice ff_siwis (mlx-audio 0.6.10); NeMo-Speech.cpp synthesize (MagpieTTS Multilingual 357M); FluidAudio Supertonic-3; macOS say fr voices"
version: "a71e4d3"
status: tried
tags: [catalog, trial, kind-model, text-to-speech, french, kokoro, mlx-audio, magpietts, supertonic, say, language-learning]
summary: "Sandbox trial on 2026-12-12, Apple M4 Mac mini, macOS 27.2: four local ways to speak French, files only, nothing played, 8 tutor-style sentences (90 words). Whisper large-v3-turbo scored every engine at 2.2% WER (2 of 90 words), the same one digit-format miss, so intelligibility did not separate them. Warm real-time factor: Kokoro-82M ff_siwis 0.055, Supertonic-3 about 0.04 per process, say 0.13 to 0.23, NeMo-Speech.cpp Magpie 0.89 per process. Nobody listened; naturalness is unjudged. All four tried."
id: "notes:fea1061a4eb3"
derived_by: "model"
sensitivity: internal
---

# Trial: four local French voices for a second-language speaking tutor

- **Task, by kind**: speak French sentences of a language lesson (A1 to B2) from a script, on the device, free, writing audio files only, for a personal speaking tutor's voice in a second language.
- **Kind of record**: sandbox trial. Nothing was played aloud. **Nobody listened to any file**, so naturalness, accent and prosody are not judged here.
- **Machine**: Apple M4 Mac mini, macOS 27.2.

## Text and scoring

Eight sentences, 90 words, covering greetings, liaison, nasal vowels, a question with "est-ce que", a number (trente-quatre), a conditional and a subjunctive: "Bonjour, je m'appelle Marie et j'habite à Lyon." and seven more of that kind. Each file was converted to 16 kHz mono and transcribed with whisper.cpp `whisper-cli` and the ggml-large-v3-turbo model, `-l fr`. WER = word edit distance to the text after lower-casing and removing punctuation and apostrophes. Whisper reads "trente-quatre" as the digits "34", which counts as 2 errors (one word against two) in every engine; that is a transcription format miss, not a voice error.

## Result

| Engine and voice | WER | Real-time factor, warm | Load / first call | Model on disk | Download | Licence |
|---|---|---|---|---|---|---|
| Kokoro-82M bf16 voice ff_siwis, mlx-audio 0.6.10, language code `f` | 2.2% (2 of 90) | 0.055 (1.64 s for 30.2 s of speech; 0.17 to 0.26 s per sentence) | load 1.5 s, first sentence 2.3 s | 327 MB model plus a 0.5 MB voice file | none (already in the Hugging Face cache) | Apache-2.0 |
| NeMo-Speech.cpp 0.3.0 `synthesize --language fr-FR`, MagpieTTS Multilingual 357M | 2.2% (2 of 90) | 0.89 per process (23.0 s wall for 25.9 s of speech, each call loads the model); the tool prints 1.55x to 1.60x realtime | each call 2.4 to 3.5 s | 564 MB model plus 81 MB codec | 645 MB, `nemo-speech pull magpie`, 64 s | NVIDIA Open Model License for the models, Apache-2.0 for the runtime |
| FluidAudio 0.18.4 `fluidaudiocli tts --backend supertonic3 --lang fr`, Supertonic-3 default voice M1, 44.1 kHz | 2.2% (2 of 90); Whisper heard "34 litres pommes", one real inserted word | about 0.04 per process (1.26 s wall for 34.0 s of speech, 0.15 to 0.19 s each) | first call 46 s with the model download and compile | 164 MB | 164 MB on first call, plus 94 MB build dependency | BigScience Open RAIL-M for the weights, Apache-2.0 for the package |
| macOS `say`: Thomas, Jacques, Amélie (fr_CA) | 2.2% each (2 of 90) | Thomas 0.23 (6.1 s for 26.4 s), Jacques 0.13 (3.3 s for 26.2 s), Amélie 0.19 (4.6 s for 24.7 s), process start included | none | system voices | none | macOS licence |

Other `say` voices listed for French on this machine: Eddy, Flo, Grandma, Grandpa, Reed, Rocko, Sandy, Shelley, in fr_FR and fr_CA variants (not run).

## Setup notes

- Kokoro: a new `uv` virtual environment, Python 3.12, `mlx-audio==0.6.10`, `misaki[en]`, `espeakng-loader`, `phonemizer-fork`, `spacy`, `num2words`, `soundfile`: 1.2 GB. mlx-audio picked the French pipeline itself (it logged "Using EspeakG2P(language='fr-fr')" and a warning that long texts may be truncated unless split with a newline); the Homebrew espeak-ng was not needed. The model and `ff_siwis` came from the offline cache; the existing environment was not touched.
- NeMo-Speech.cpp: the 0.3.0 macOS Metal archive from an earlier trial (7239335 bytes); French needs `--language fr-FR`; five built-in speakers, the default one was used.
- FluidAudio: the CLI product was built in a copy of the 0.18.4 clone with `swift build -c release --product fluidaudiocli` in 102 s; the clone itself was not modified. The model card page lists `~398 MB`; the default variant downloaded 164 MB.

## What this does not show

No listening: a voice can score 0 errors and still sound robotic or foreign. WER on eight short sentences cannot rank engines that all transcribe cleanly. Kokoro's French has one voice, trained on under 11 hours (grade B- in the model's own voice table). Times are on one machine, warm caches, one run each. Per-process times of NeMo, FluidAudio and `say` include starting the program, so they overstate the cost inside a server that keeps the model loaded; Kokoro's figure is inside one process.

## Cost

No tokens beyond the session, no money. Downloads: 645 MB (NeMo models), 164 MB (Supertonic-3 model) and about 94 MB (a Swift build dependency) into the tools' own cache folders; a 1.2 GB virtual environment in the sandbox.
